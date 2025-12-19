#!/usr/bin/env python3
"""
elorating.py
---------------------------

Self-contained Glicko-2 rating system for image folders.

Includes:
    - Full Glicko-2 implementation (Rating, Glicko2).
    - Library-style API for rating folders (players).

Usage pattern in a larger system:

1. state = load_state(state_path, new_session=False)
2. fetch_images(state, root_dir)   # ensure folders are registered as players
3. Loop:
     key1, key2 = choose_two(state, comparison_count)
     # show images for key1, key2, get outcome ("1" or "2")
     rate_match(state, key1, key2, outcome)
     comparison_count += 1
     save_state(state_path, state)
4. Check convergence with all_rd_below(...)
5. Inspect ranking with get_leaderboard(state).

Every immediate subfolder under `root_dir` is treated as a player.
"""

import json
import math
import os
import random
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Tuple, List

# ============================================================================
#                         GLICKO-2 IMPLEMENTATION
# ============================================================================

# Tuned Glicko-2 parameters for static images
MU = 1500.0
PHI = 350.0
SIGMA = 1e-8   # very low volatility (images do not evolve)
TAU = 1.2
EPSILON = 1e-6

# Actual-score constants
WIN = 1.0
DRAW = 0.5
LOSS = 0.0


class Rating(object):
    def __init__(self, mu: float = MU, phi: float = PHI, sigma: float = SIGMA):
        self.mu = mu
        self.phi = phi
        self.sigma = sigma

    def __repr__(self):
        c = type(self)
        args = (c.__module__, c.__name__, self.mu, self.phi, self.sigma)
        return '%s.%s(mu=%.3f, phi=%.3f, sigma=%.3f)' % args


class Glicko2(object):
    def __init__(
        self,
        mu: float = MU,
        phi: float = PHI,
        sigma: float = SIGMA,
        tau: float = TAU,
        epsilon: float = EPSILON,
    ):
        self.mu = mu
        self.phi = phi
        self.sigma = sigma
        self.tau = tau
        self.epsilon = epsilon

    def create_rating(self, mu=None, phi=None, sigma=None) -> Rating:
        if mu is None:
            mu = self.mu
        if phi is None:
            phi = self.phi
        if sigma is None:
            sigma = self.sigma
        return Rating(mu, phi, sigma)

    def scale_down(self, rating: Rating, ratio: float = 173.7178) -> Rating:
        mu = (rating.mu - self.mu) / ratio
        phi = rating.phi / ratio
        return self.create_rating(mu, phi, rating.sigma)

    def scale_up(self, rating: Rating, ratio: float = 173.7178) -> Rating:
        mu = rating.mu * ratio + self.mu
        phi = rating.phi * ratio
        return self.create_rating(mu, phi, rating.sigma)

    def reduce_impact(self, rating: Rating) -> float:
        """g(RD): reduces impact as a function of opponent RD."""
        return 1.0 / math.sqrt(1.0 + (3.0 * rating.phi ** 2) / (math.pi ** 2))

    def expect_score(self, rating: Rating, other_rating: Rating, impact: float) -> float:
        return 1.0 / (1.0 + math.exp(-impact * (rating.mu - other_rating.mu)))

    def determine_sigma(self, rating: Rating, difference: float, variance: float) -> float:
        """Iterative sigma update from Glicko-2 paper."""
        phi = rating.phi
        diff_sq = difference ** 2
        alpha = math.log(rating.sigma ** 2)

        def f(x):
            tmp = phi ** 2 + variance + math.exp(x)
            a = math.exp(x) * (diff_sq - tmp) / (2.0 * tmp ** 2)
            b = (x - alpha) / (self.tau ** 2)
            return a - b

        a = alpha
        if diff_sq > phi ** 2 + variance:
            b = math.log(diff_sq - phi ** 2 - variance)
        else:
            k = 1
            while f(alpha - k * math.sqrt(self.tau ** 2)) < 0:
                k += 1
            b = alpha - k * math.sqrt(self.tau ** 2)

        f_a, f_b = f(a), f(b)

        while abs(b - a) > self.epsilon:
            c = a + (a - b) * f_a / (f_b - f_a)
            f_c = f(c)
            if f_c * f_b < 0:
                a, f_a = b, f_b
            else:
                f_a /= 2.0
            b, f_b = c, f_c

        return math.exp(a / 2.0)

    def rate(self, rating: Rating, series: List[Tuple[float, Rating]]) -> Rating:
        """
        Update rating from a series of (actual_score, opponent_rating).
        """
        rating = self.scale_down(rating)

        if not series:
            # no games played: only inflate phi by sigma
            phi_star = math.sqrt(rating.phi ** 2 + rating.sigma ** 2)
            return self.scale_up(self.create_rating(rating.mu, phi_star, rating.sigma))

        variance_inv = 0.0
        difference = 0.0

        for actual_score, other_rating in series:
            other_rating = self.scale_down(other_rating)
            impact = self.reduce_impact(other_rating)
            expected = self.expect_score(rating, other_rating, impact)
            variance_inv += impact ** 2 * expected * (1.0 - expected)
            difference += impact * (actual_score - expected)

        difference /= variance_inv
        variance = 1.0 / variance_inv

        sigma = self.determine_sigma(rating, difference, variance)
        phi_star = math.sqrt(rating.phi ** 2 + sigma ** 2)

        phi = 1.0 / math.sqrt(1.0 / phi_star ** 2 + 1.0 / variance)
        mu = rating.mu + phi ** 2 * (difference / variance)

        return self.scale_up(self.create_rating(mu, phi, sigma))

    def rate_1vs1(self, rating1: Rating, rating2: Rating, drawn: bool = False) -> Tuple[Rating, Rating]:
        """
        Convenience: update two ratings from a single 1v1 match.
        """
        return (
            self.rate(rating1, [(DRAW if drawn else WIN, rating2)]),
            self.rate(rating2, [(DRAW if drawn else LOSS, rating1)]),
        )


# Single global Glicko-2 environment for the folder-rating logic
ENV = Glicko2()


# ============================================================================
#                  FOLDER / IMAGE RATING IMPLEMENTATION
# ============================================================================

@dataclass
class PlayerState:
    """Stored state for a single folder/image 'player'."""
    mu: float
    phi: float
    sigma: float
    wins: int = 0
    losses: int = 0
    games: int = 0
    path: str = ""

    @classmethod
    def from_rating(cls, rating: Rating, path: str) -> "PlayerState":
        return cls(mu=rating.mu, phi=rating.phi, sigma=rating.sigma, path=path)

    def to_rating(self) -> Rating:
        return Rating(self.mu, self.phi, self.sigma)


# ----------------------------------------------------------------------------
#                           STATE MANAGEMENT
# ----------------------------------------------------------------------------

def load_state(state_path: Path, new_session: bool = False) -> Dict:
    """
    Load rating state from JSON. If new_session or file missing, create fresh.
    JSON is authoritative for comparison_count.
    """
    if new_session or not state_path.exists():
        return {
            "folders": {},
            "comparison_count": 0
        }

    with open(state_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Remove legacy fields if any
    for _, v in data.get("folders", {}).items():
        if "draws" in v:
            del v["draws"]

    # Ensure key exists
    if "comparison_count" not in data:
        data["comparison_count"] = 0

    return data



def save_state(state_path: Path, state: Dict, retries: int = 20, delay: float = 0.05) -> None:
    """
    Save JSON with retry logic AND automatically increment comparison_count.
    This makes the JSON file the single source of truth.
    """

    # Ensure directory exists
    state_path.parent.mkdir(parents=True, exist_ok=True)

    # Ensure comparison_count exists
    if "comparison_count" not in state:
        state["comparison_count"] = 0

    # Increment counter automatically
    state["comparison_count"] += 1

    tmp = state_path.with_suffix(".tmp")

    # Write temp JSON file
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)

    # Try replacing atomically
    for _ in range(retries):
        try:
            os.replace(tmp, state_path)
            return
        except (PermissionError, FileNotFoundError):
            time.sleep(delay)

    raise PermissionError(f"Could not overwrite {state_path}. Close other programs.")




def _folder_key(folder: Path) -> str:
    """Key for a folder in the rating dict (here: just the folder name)."""
    return folder.name


def find_leaf_folders(root: Path) -> List[Path]:
    """
    Return all immediate subfolders of `root`.

    Every subfolder is treated as a 'player', regardless of contents.
    """
    return [p for p in root.iterdir() if p.is_dir()]


def fetch_images(state: Dict, root: Path) -> None:
    """
    Ensure that every immediate subfolder under `root` has a player.

    - Adds new players for new folders.
    - Removes players whose folders no longer exist.
    - Updates stored 'path' for existing players.
    """
    folders = find_leaf_folders(root)
    valid_keys = set()

    for folder in folders:
        key = _folder_key(folder)
        valid_keys.add(key)
        if key not in state["folders"]:
            rating = ENV.create_rating()
            state["folders"][key] = asdict(PlayerState.from_rating(rating, str(folder)))
        else:
            state["folders"][key]["path"] = str(folder)

    # Remove players whose folders disappeared
    for k in list(state["folders"].keys()):
        if k not in valid_keys:
            del state["folders"][k]


# ----------------------------------------------------------------------------
#                          MATCH / UPDATE FUNCTIONS
# ----------------------------------------------------------------------------

def choose_two(
    state: Dict,
    comparison_count: int,
    warmup_random: int = 20,
    exploration_rate: float = 0.30
) -> Tuple[str, str]:
    """
    Select two players to compare.

    Behaviour:
      - For the first `warmup_random` comparisons (comparison_count < warmup_random):
          * return a purely random pair

      - After that:
          * with probability `exploration_rate`:
                return a purely random pair
          * otherwise:
                pick the player with highest RD (phi) and compare
                it against its neighbor in the current mu leaderboard.

    Parameters
    ----------
    state : dict
        Rating state (must contain "folders").
    comparison_count : int
        Number of comparisons already performed (maintained by caller).
    warmup_random : int
        Number of initial comparisons that are purely random.
    exploration_rate : float
        Probability of choosing a random pair after warmup.

    Returns
    -------
    (key1, key2) : Tuple[str, str]
        Keys of the two players to compare.
    """
    keys = list(state["folders"].keys())
    n = len(keys)
    if n < 2:
        raise RuntimeError("Need at least two folders.")

    # Warmup: pure random
    if comparison_count < warmup_random:
        return tuple(random.sample(keys, 2))

    # After warmup: exploration
    if random.random() < exploration_rate:
        return tuple(random.sample(keys, 2))

    # Exploitation: highest RD vs neighbor in mu leaderboard
    players = [(k, PlayerState(**state["folders"][k])) for k in keys]
    players.sort(key=lambda kv: kv[1].mu, reverse=True)
    keys_sorted = [k for k, _ in players]

    phis = [p.phi for _, p in players]
    max_rd_idx = max(range(n), key=lambda i: phis[i])

    if max_rd_idx == 0:
        neighbor_idx = 1
    elif max_rd_idx == n - 1:
        neighbor_idx = n - 2
    else:
        neighbor_idx = max_rd_idx - 1 if random.random() < 0.5 else max_rd_idx + 1

    key1 = keys_sorted[max_rd_idx]
    key2 = keys_sorted[neighbor_idx]
    return key1, key2


def rate_match(state: Dict, key1: str, key2: str, outcome: str) -> None:
    """
    Update ratings for a single comparison.

    Parameters
    ----------
    state : dict
        Rating state.
    key1, key2 : str
        Keys of the two players compared.
    outcome : str
        "1" if key1 wins, "2" if key2 wins.
    """
    A = PlayerState(**state["folders"][key1])
    B = PlayerState(**state["folders"][key2])

    if outcome == "1":
        rA, rB = ENV.rate_1vs1(A.to_rating(), B.to_rating(), drawn=False)
        A.wins += 1
        B.losses += 1
    elif outcome == "2":
        rB, rA = ENV.rate_1vs1(B.to_rating(), A.to_rating(), drawn=False)
        B.wins += 1
        A.losses += 1
    else:
        raise ValueError("Outcome must be '1' or '2'.")

    A.games += 1
    B.games += 1

    A.mu, A.phi, A.sigma = rA.mu, rA.phi, rA.sigma
    B.mu, B.phi, B.sigma = rB.mu, rB.phi, rB.sigma

    state["folders"][key1] = asdict(A)
    state["folders"][key2] = asdict(B)


# ----------------------------------------------------------------------------
#                          INSPECTION / STOPPING
# ----------------------------------------------------------------------------

def get_leaderboard(state: Dict) -> List[Tuple[str, PlayerState]]:
    """
    Return a list of (key, PlayerState) sorted by mu descending.
    """
    players = [(k, PlayerState(**v)) for k, v in state["folders"].items()]
    players.sort(key=lambda kv: kv[1].mu, reverse=True)
    return players


def all_rd_below(state: Dict, threshold: float) -> bool:
    """
    True if every player's RD (phi) <= threshold.
    """
    return all(v["phi"] <= threshold for v in state["folders"].values())

"""
Django-adapted Elo Rating system for medical image comparison.
Based on Glicko-2 rating system.
"""

import math
from dataclasses import dataclass
from typing import Dict, Tuple, List
import random

# Glicko-2 parameters optimized for medical images
MU = 1500.0
PHI = 350.0
SIGMA = 1e-8   # very low volatility (images do not evolve)
TAU = 1.2
EPSILON = 1e-6

# Score constants
WIN = 1.0
DRAW = 0.5
LOSS = 0.0


class Rating:
    def __init__(self, mu: float = MU, phi: float = PHI, sigma: float = SIGMA):
        self.mu = mu
        self.phi = phi
        self.sigma = sigma

    def __repr__(self):
        return f'Rating(mu={self.mu:.3f}, phi={self.phi:.3f}, sigma={self.sigma:.3f})'


class Glicko2:
    def __init__(self, mu: float = MU, phi: float = PHI, sigma: float = SIGMA, 
                 tau: float = TAU, epsilon: float = EPSILON):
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
        """Update rating from a series of (actual_score, opponent_rating)."""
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
        """Update two ratings from a single 1v1 match."""
        return (
            self.rate(rating1, [(DRAW if drawn else WIN, rating2)]),
            self.rate(rating2, [(DRAW if drawn else LOSS, rating1)]),
        )


# Global Glicko-2 environment
ENV = Glicko2()


# Django-specific functions for session management

def choose_two_from_folders(folder_ratings: Dict[str, Dict], comparison_count: int = 0, 
                           warmup_random: int = 20, exploration_rate: float = 0.30) -> Tuple[str, str]:
    """
    Choose two image folders for comparison based on the original elojarjestelma strategy.
    
    This implements the exact algorithm from the original elojarjestelma/elorating.py:
    - Random warmup period for initial ratings
    - Exploration vs exploitation balance  
    - Highest uncertainty vs neighbor in leaderboard
    
    Args:
        folder_ratings: Dict with folder keys and rating data (state["folders"])
        comparison_count: Number of comparisons done so far
        warmup_random: Number of random comparisons during warmup (default 20)
        exploration_rate: Probability of random selection after warmup (default 0.30)
        
    Returns:
        Tuple of two folder keys to compare
    """
    keys = list(folder_ratings.keys())
    n = len(keys)
    
    if n < 2:
        raise ValueError("Need at least two folders to compare")
    
    # Warmup period: random selection to establish initial ratings
    if comparison_count < warmup_random:
        return tuple(random.sample(keys, 2))
    
    # After warmup: exploration 
    if random.random() < exploration_rate:
        return tuple(random.sample(keys, 2))
        
    # Exploitation: highest RD vs neighbor in mu leaderboard
    # Convert to PlayerState-like objects for sorting
    players = []
    for k in keys:
        rating_data = folder_ratings[k]
        # Create a simple object to match the original sorting logic
        player = type('Player', (), {
            'mu': rating_data['mu'],
            'phi': rating_data['phi'],
            'sigma': rating_data['sigma']
        })()
        players.append((k, player))
    
    # Sort by mu descending (leaderboard order)
    players.sort(key=lambda kv: kv[1].mu, reverse=True)
    keys_sorted = [k for k, _ in players]
    
    # Get phi values in sorted order
    phis = [p.phi for _, p in players]
    
    # Find index of highest RD (phi)
    max_rd_idx = max(range(n), key=lambda i: phis[i])
    
    # Choose neighbor based on position
    if max_rd_idx == 0:
        neighbor_idx = 1
    elif max_rd_idx == n - 1:
        neighbor_idx = n - 2
    else:
        neighbor_idx = max_rd_idx - 1 if random.random() < 0.5 else max_rd_idx + 1
    
    key1 = keys_sorted[max_rd_idx]
    key2 = keys_sorted[neighbor_idx]
    return key1, key2


def rate_comparison(folder1_rating: Dict, folder2_rating: Dict, winner: str) -> Tuple[Dict, Dict]:
    """
    Update ratings based on comparison result.
    
    This implements the same logic as the original rate_match function from elojarjestelma.
    
    Args:
        folder1_rating: Rating dict for first folder
        folder2_rating: Rating dict for second folder  
        winner: "1" if folder1 wins, "2" if folder2 wins
        
    Returns:
        Tuple of updated rating dicts
    """
    # Create Rating objects from the dict data 
    rating_A = Rating(folder1_rating['mu'], folder1_rating['phi'], folder1_rating['sigma'])
    rating_B = Rating(folder2_rating['mu'], folder2_rating['phi'], folder2_rating['sigma'])
    
    # Update ratings based on outcome (matches original rate_match logic)
    if winner == "1":
        new_rating_A, new_rating_B = ENV.rate_1vs1(rating_A, rating_B, drawn=False)
        wins_A = folder1_rating.get('wins', 0) + 1
        losses_A = folder1_rating.get('losses', 0)
        wins_B = folder2_rating.get('wins', 0)
        losses_B = folder2_rating.get('losses', 0) + 1
    elif winner == "2":
        new_rating_B, new_rating_A = ENV.rate_1vs1(rating_B, rating_A, drawn=False)
        wins_A = folder1_rating.get('wins', 0)
        losses_A = folder1_rating.get('losses', 0) + 1
        wins_B = folder2_rating.get('wins', 0) + 1
        losses_B = folder2_rating.get('losses', 0)
    else:
        raise ValueError("Winner must be '1' or '2'")
    
    # Build updated rating dictionaries
    updated_A = {
        'mu': new_rating_A.mu,
        'phi': new_rating_A.phi,
        'sigma': new_rating_A.sigma,
        'games': folder1_rating.get('games', 0) + 1,
        'wins': wins_A,
        'losses': losses_A
    }
    
    updated_B = {
        'mu': new_rating_B.mu,
        'phi': new_rating_B.phi,
        'sigma': new_rating_B.sigma,
        'games': folder2_rating.get('games', 0) + 1,
        'wins': wins_B,
        'losses': losses_B
    }
    
    return updated_A, updated_B


def is_converged(folder_ratings: Dict[str, Dict], threshold: float = 120.0) -> bool:
    """
    Check if all ratings have converged (low uncertainty).
    
    Uses the same threshold as the original elojarjestelma implementation (120.0).
    """
    return all(rating['phi'] <= threshold for rating in folder_ratings.values())


def get_leaderboard(folder_ratings: Dict[str, Dict]) -> List[Tuple[str, Dict]]:
    """Get folders sorted by rating (mu) in descending order."""
    return sorted(folder_ratings.items(), key=lambda x: x[1]['mu'], reverse=True)


def create_initial_rating() -> Dict:
    """Create initial rating dict for a new folder."""
    rating = ENV.create_rating()
    return {
        'mu': rating.mu,
        'phi': rating.phi, 
        'sigma': rating.sigma,
        'games': 0,
        'wins': 0,
        'losses': 0
    }
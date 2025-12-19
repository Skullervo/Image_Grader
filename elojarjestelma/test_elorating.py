from pathlib import Path
from elorating import (
    load_state,
    save_state,
    fetch_images,
    choose_two,
    rate_match,
    get_leaderboard,
    all_rd_below
)

# polut testikansioon ja leaderboard -jsontiedostoon
ROOT_DIR = Path(r"D:\ICH\Rater\tournament\test")
STATE_FILE = Path(r"D:\ICH\Rater\tournament\ratings.json")
# ------------------------

def main():
    # Lataa tai tee uusi leaderboard
    # new_session = True: Tekee uuden ratings-tiedoston default-tuloksilal
    #  new_session = False: lataa olemassaolevat tulokset ja jatkaa niistä
    state = load_state(STATE_FILE, new_session=False)

    # hae kansiot 
    fetch_images(state, ROOT_DIR)

    # valitse kaksi kuvaa, jos  epävarmuudet vielä liian isoja:
    if not all_rd_below(state, threshold=120.0):
        k1, k2 = choose_two(state, state["comparison_count"])
        print(f"Chosen pair: {k1} vs {k2}")
    else:
        print("\nTermination: ALL RD <= 120.")
        return  # tai break


    # tässä automaattisesti valittu tulos, raterissa tämä tulee radiologilta
    outcome = "1" #tai "2", kumpi kuva voittaa

    # glicko laskee uuden ratingin ja tallentaa tulokset jsoniin
    rate_match(state, k1, k2, outcome)
    save_state(STATE_FILE, state)

    # printtaa leaderboardi, tätä ei perjaatteessa tarvi kun tiedot menee .jsonille kuitenkin
    print("Nr. of comparisons:", state["comparison_count"])
    print("\nLeaderboard:")
    for rank, (key, ps) in enumerate(get_leaderboard(state), 1):
        print(f"{rank:2}. {key:<10} μ={ps.mu:7.2f}  RD={ps.phi:6.2f}  G={ps.games}")

    

if __name__ == "__main__":
    main()

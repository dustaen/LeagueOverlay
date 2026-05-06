import requests
import urllib3
import tkinter as tk
import time
import os

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

session = requests.Session()
session.verify = False

def get_stats():


    try:
        response_active = session.get("https://127.0.0.1:2999/liveclientdata/activeplayer", timeout=1)

        if response.status_code != 200:
            return
        
        active_data = response_active.json()
        my_name = active_data['summonerName']
        current_gold = active_data['currentGold']
        response_list = session.get("https://127.0.0.1:2999/liveclientdata/playerlist", timeout=1)
        player_list = response_list.json()

        for player in player_list:
            if player['summonerName'] == my_name:
                scores = player['scores']
                os.system('cls' if os.name == 'nt' else 'clear')
                print(f"Name: {my_name}")
                print(f"Level: {player['level']}")
                print(f"Gold: {current_gold}")
                print(f"Kills: {scores['kills']}, Deaths: {scores['deaths']}, Assists: {scores['assists']}, CS: {scores['creepScore']}")
                break
    except Exception as e:
        pass

if __name__ == "__main__":
    while True:
        get_stats()
        time.sleep(0.2)
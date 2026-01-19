import requests
import pandas as pd
import json
import os
from datetime import datetime
import time

def get_current_season_schedule():
    data_dir = '../data/current'
    os.makedirs(data_dir, exist_ok=True)
    base_url = "https://cdn.nba.com/static/json/staticData/scheduleLeagueV2.json"
    
    try:
        print("Fetching NBA schedule data...")
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.nba.com/',
            'Origin': 'https://www.nba.com'
        }
        
        response = requests.get(base_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        games = []
        league_schedule = data.get('leagueSchedule', {})
        game_dates = league_schedule.get('gameDates', [])
        
        print(f"Found {len(game_dates)} game dates")
        
        for game_date in game_dates:
            date_str = game_date.get('gameDate', '')
            games_list = game_date.get('games', [])
            
            for game in games_list:
                game_info = {
                    'game_id': game.get('gameId'),
                    'date': date_str,
                    'home_team': game.get('homeTeam', {}).get('teamName'),
                    'home_team_abbr': game.get('homeTeam', {}).get('teamTricode'),
                    'home_team_id': game.get('homeTeam', {}).get('teamId'),
                    'away_team': game.get('awayTeam', {}).get('teamName'),
                    'away_team_abbr': game.get('awayTeam', {}).get('teamTricode'),
                    'away_team_id': game.get('awayTeam', {}).get('teamId'),
                    'game_status': game.get('gameStatus'),
                    'game_status_text': game.get('gameStatusText'),
                    'arena': game.get('arena', {}).get('arenaName'),
                    'city': game.get('arena', {}).get('arenaCity'),
                    'state': game.get('arena', {}).get('arenaState'),
                    'period': game.get('period'),
                    'home_score': game.get('homeTeam', {}).get('score'),
                    'away_score': game.get('awayTeam', {}).get('score'),
                    'game_time_utc': game.get('gameTimeUTC'),
                    'game_et': game.get('gameEt')
                }
                games.append(game_info)
        
        print(f"Total games found: {len(games)}")
        
        df = pd.DataFrame(games)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        csv_filename = os.path.join(data_dir, f'nba_schedule_current_season.csv')
        df.to_csv(csv_filename, index=False)
        print(f"Schedule saved to: {csv_filename}")
        
        json_filename = os.path.join(data_dir, f'nba_schedule_current_season.json')
        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(games, f, indent=2, ensure_ascii=False)
        print(f"Schedule saved to: {json_filename}")
        
        raw_filename = os.path.join(data_dir, f'nba_schedule_raw_{timestamp}.json')
        with open(raw_filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"Raw data saved to: {raw_filename}")
        print(f"\nSchedule Summary:")
        print(f"Games scheduled: {len(df)}")
        print(f"Date range: {df['date'].min()} to {df['date'].max()}")
        
        status_counts = df['game_status_text'].value_counts()
        print(f"\nGame status:")
        for status, count in status_counts.items():
            print(f"  {status}: {count}")
            
        return df
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None

def get_schedule_alternative():
    try:
        print("Trying alternative API endpoint...")
        
        url = "https://data.nba.com/data/10s/v2015/json/mobile_teams/nba/2023/league/00_full_schedule.json"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://www.nba.com/'
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        games = []
        months = data.get('lscd', [])
        
        for month in months:
            month_data = month.get('mscd', {})
            game_dates = month_data.get('g', [])
            
            for game in game_dates:
                game_info = {
                    'game_id': game.get('gid'),
                    'date': game.get('gdte'),
                    'home_team': game.get('h', {}).get('tn'),
                    'home_team_abbr': game.get('h', {}).get('tc'),
                    'away_team': game.get('v', {}).get('tn'),
                    'away_team_abbr': game.get('v', {}).get('tc'),
                    'arena': game.get('ac'),
                    'city': game.get('ac'),
                    'game_time_utc': game.get('utctm'),
                    'status': game.get('st')
                }
                games.append(game_info)
        
        df = pd.DataFrame(games)
        
        data_dir = '../data/current'
        os.makedirs(data_dir, exist_ok=True)
        
        alt_filename = os.path.join(data_dir, 'nba_schedule_alternative.csv')
        df.to_csv(alt_filename, index=False)
        print(f"Alternative schedule saved to: {alt_filename}")
        
        return df
        
    except Exception as e:
        print(f"Alternative method also failed: {e}")
        return None

if __name__ == "__main__":
    print("NBA Current Season Schedule Fetcher")
    print("=" * 50)
    
    schedule_df = get_current_season_schedule()
    
    if schedule_df is None or schedule_df.empty:
        print("\nMain method failed, trying alternative...")
        schedule_df = get_schedule_alternative()
    
    if schedule_df is not None and not schedule_df.empty:
        print(f"\nSuccess! Schedule data has been saved to ../data/current/")
        print(f"Sample of the schedule:")
        print(schedule_df[['date', 'away_team_abbr', 'home_team_abbr', 'game_status_text']].head(10))
    else:
        print("\nFailed to retrieve schedule data from all sources")
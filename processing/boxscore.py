import time
import pandas as pd
from nba_api.stats.endpoints import leaguegamefinder, boxscoretraditionalv2
from nba_api.live.nba.endpoints import boxscore
from nba_api.stats.static import teams
import os
import json
from datetime import datetime


class boxscore_fetcher:
    def __init__(self, season, start_date=None):
        self.season = season
        self.current_season = self.get_current_season()
        self.is_live = (season == self.current_season)
        self.start_date = pd.to_datetime(start_date) if start_date else None

        base_dir = '../data/live' if self.is_live else '../data/historical'
        os.makedirs(base_dir, exist_ok=True)

        self.progress_file = f'{base_dir}/nba_progress_{season}.json'
        self.output_file = f'{base_dir}/nba_boxscores_{season}.csv'
        self.schedule_csv_path = '../data/current/nba_schedule_current_season.csv'
        self.games_processed = set()
        self.load_progress()

    def get_current_season(self):
        today = datetime.today()
        year = today.year
        if today.month >= 10:
            start_year = year
            end_year = (year + 1) % 100
        else:
            start_year = year - 1
            end_year = year % 100
        return f"{start_year}-{end_year:02d}"

    def load_progress(self):
        if os.path.exists(self.progress_file):
            with open(self.progress_file, 'r') as f:
                data = json.load(f)
                self.games_processed = set(data.get('games_processed', []))
            print(f"loaded progress: {len(self.games_processed)} games already done")
        else:
            print("starting fresh")

    def save_progress(self):
        with open(self.progress_file, 'w') as f:
            json.dump({'games_processed': list(self.games_processed)}, f)

    def check_completion_status(self):
        if not os.path.exists(self.output_file):
            return 'fetch', 0, 0

        df = pd.read_csv(self.output_file)
        unique_games_in_csv = df['GAME_ID'].nunique() if 'GAME_ID' in df.columns else 0

        games = self.get_all_games()
        total_games = len(games)

        print(f"\nstatus check:")
        print(f"  games in csv: {unique_games_in_csv}")
        print(f"  total games: {total_games}")

        if unique_games_in_csv >= total_games:
            print(f"  all games already fetched")
            return 'complete', unique_games_in_csv, total_games
        else:
            print(f"  need to fetch {total_games - unique_games_in_csv} more")
            return 'fetch', unique_games_in_csv, total_games

    def get_all_games(self):
        print(f"fetching all games for {self.season}...")
        if self.is_live:
            return self.get_live_games_from_csv()
        else:
            return self.get_historical_games()

    def get_historical_games(self):
        gamefinder = leaguegamefinder.LeagueGameFinder(
            season_nullable=self.season,
            league_id_nullable='00',
            season_type_nullable='Regular Season'
        )
        games = gamefinder.get_data_frames()[0]
        games = games.drop_duplicates(subset=['GAME_ID'], keep='first')
        games = games.sort_values('GAME_DATE')
        print(f"found {len(games)} games")
        return games

    def get_live_games_from_csv(self):
        print("reading games from schedule csv for live season...")
        
        if not os.path.exists(self.schedule_csv_path):
            print(f"schedule csv not found")
            return pd.DataFrame(columns=['GAME_ID', 'GAME_DATE'])

        schedule_df = pd.read_csv(self.schedule_csv_path)

        if 'game_id' not in schedule_df.columns:
            print("game_id column not found")
            return pd.DataFrame(columns=['GAME_ID', 'GAME_DATE'])

        if 'date' in schedule_df.columns:
            schedule_df['GAME_DATE'] = pd.to_datetime(schedule_df['date'])
        else:
            print("date column not found")
            return pd.DataFrame(columns=['GAME_ID', 'GAME_DATE'])

        schedule_df['GAME_ID'] = schedule_df['game_id'].astype(str)

        if self.start_date:
            schedule_df = schedule_df[schedule_df['GAME_DATE'] >= self.start_date]
            print(f"filtering from {self.start_date.strftime('%m/%d/%Y')}...")

        schedule_df = schedule_df.sort_values('GAME_DATE')
        
        print(f"found {len(schedule_df)} games")
        
        return schedule_df[['GAME_ID', 'GAME_DATE']]

    def fetch_boxscore(self, game_id):
        if self.is_live:
            return self.fetch_live_boxscore(game_id)
        else:
            return self.fetch_historical_boxscore(game_id)

    def fetch_historical_boxscore(self, game_id):
        max_retries = 3
        for attempt in range(max_retries):
            try:
                time.sleep(0.6)
                boxscore_data = boxscoretraditionalv2.BoxScoreTraditionalV2(game_id=game_id)
                player_stats = boxscore_data.player_stats.get_data_frame()
                return player_stats
            except Exception as e:
                print(f"\n  attempt {attempt + 1}/{max_retries} failed for {game_id}: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(5)
                else:
                    print(f"  all retries exhausted for {game_id}")
                    return None
        return None

    def fetch_live_boxscore(self, game_id):
        max_retries = 3
        for attempt in range(max_retries):
            try:
                time.sleep(0.6)
                
                box = boxscore.BoxScore(game_id="00" + game_id)
                home_stats = box.home_team.get_dict()
                away_stats = box.away_team.get_dict()
                
                player_stats_list = []
                
                home_team_id = home_stats.get('teamId')
                home_team_abbr = home_stats.get('teamTricode', 'UNK')
                
                for player in home_stats['players']:
                    player_stat = self.parse_live_player_stats(
                        player, game_id, home_team_id, home_team_abbr
                    )
                    if player_stat:
                        player_stats_list.append(player_stat)
                
                away_team_id = away_stats.get('teamId')
                away_team_abbr = away_stats.get('teamTricode', 'UNK')
                
                for player in away_stats['players']:
                    player_stat = self.parse_live_player_stats(
                        player, game_id, away_team_id, away_team_abbr
                    )
                    if player_stat:
                        player_stats_list.append(player_stat)
                
                if player_stats_list:
                    df = pd.DataFrame(player_stats_list)
                    return df
                else:
                    print(f"  no player stats found for {game_id}")
                    return None
                    
            except Exception as e:
                print(f"\n  attempt {attempt + 1}/{max_retries} failed for {game_id}: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(5)
                else:
                    print(f"  all retries exhausted for {game_id}")
                    return None
        return None

    def parse_live_player_stats(self, player_data, game_id, team_id, team_abbr):
        try:
            stats = player_data.get('statistics', {})

            if stats.get('minutesCalculated') == 'PT00M':
                return None
            
            player_stats = {
                'GAME_ID': game_id,
                'TEAM_ID': team_id,
                'TEAM_ABBREVIATION': team_abbr,
                'TEAM_CITY': '',
                'PLAYER_ID': player_data.get('personId'),
                'PLAYER_NAME': player_data.get('name', ''),
                'NICKNAME': player_data.get('familyName', ''),
                'START_POSITION': player_data.get('starter', '') if player_data.get('starter') else '',
                'COMMENT': '',
                'MIN': stats.get('minutesCalculated', 'PT00M'),
                'FGM': stats.get('fieldGoalsMade', 0),
                'FGA': stats.get('fieldGoalsAttempted', 0),
                'FG_PCT': stats.get('fieldGoalsPercentage', 0),
                'FG3M': stats.get('threePointersMade', 0),
                'FG3A': stats.get('threePointersAttempted', 0),
                'FG3_PCT': stats.get('threePointersPercentage', 0),
                'FTM': stats.get('freeThrowsMade', 0),
                'FTA': stats.get('freeThrowsAttempted', 0),
                'FT_PCT': stats.get('freeThrowsPercentage', 0),
                'OREB': stats.get('reboundsOffensive', 0),
                'DREB': stats.get('reboundsDefensive', 0),
                'REB': stats.get('reboundsTotal', 0),
                'AST': stats.get('assists', 0),
                'STL': stats.get('steals', 0),
                'BLK': stats.get('blocks', 0),
                'TO': stats.get('turnovers', 0),
                'PF': stats.get('foulsPersonal', 0),
                'PTS': stats.get('points', 0),
                'PLUS_MINUS': stats.get('plusMinusPoints', 0)
            }
            
            return player_stats
            
        except Exception as e:
            print(f"    error parsing player stats: {e}")
            return None

    def parse_minutes(self, minutes_str):
        try:
            if not minutes_str or minutes_str == 'PT00M':
                return 0.0

            minutes_str = minutes_str.replace('PT', '')

            minutes = 0
            seconds = 0
            
            if 'M' in minutes_str:
                parts = minutes_str.split('M')
                minutes = int(parts[0])
                if len(parts) > 1 and 'S' in parts[1]:
                    seconds = int(parts[1].replace('S', ''))
            elif 'S' in minutes_str:
                seconds = int(minutes_str.replace('S', ''))
            
            return round(minutes + seconds / 60, 1)
            
        except Exception as e:
            print(f"    error parsing minutes '{minutes_str}': {e}")
            return 0.0

    def fetch_all_boxscores(self):
        games = self.get_all_games()
        
        if games.empty:
            print("no games found")
            return False
        
        games_to_process = games[~games['GAME_ID'].isin(self.games_processed)]

        print(f"\nprocessing {len(games_to_process)} remaining games...")
        print(f"already done: {len(self.games_processed)} games\n")

        all_boxscores = []

        if os.path.exists(self.output_file):
            existing_data = pd.read_csv(self.output_file)
            all_boxscores.append(existing_data)
            print(f"loaded {len(existing_data)} existing records\n")

        failed_games = []

        for idx, (_, game) in enumerate(games_to_process.iterrows(), 1):
            game_id = game['GAME_ID']
            game_date = game['GAME_DATE']

            print(f"[{idx}/{len(games_to_process)}] fetching {game_id} ({game_date})...", end='')

            boxscore_df = self.fetch_boxscore(game_id)

            if boxscore_df is not None and not boxscore_df.empty:
                all_boxscores.append(boxscore_df)
                self.games_processed.add(game_id)
                print(f" ok ({len(boxscore_df)} players)")

                if idx % 10 == 0:
                    self.save_intermediate_results(all_boxscores)
                    print(f"  saved checkpoint at {idx} games")
            else:
                print(f" failed")
                failed_games.append(game_id)
                
                if boxscore_df is not None:
                    failed_games = []
                
                if len(failed_games) >= 5:
                    recent_failures = failed_games[-5:]
                    print(f"\n5 consecutive failures. stopping.")
                    print(f"failed games: {recent_failures}")
                    self.save_intermediate_results(all_boxscores)
                    print(f"\nstopped at game {idx}/{len(games_to_process)}")
                    print(f"run again to continue")
                    return False

        self.save_intermediate_results(all_boxscores)

        if failed_games:
            print(f"\ncompleted with {len(failed_games)} failed games:")
            for game_id in failed_games[:10]:
                print(f"  - {game_id}")
            if len(failed_games) > 10:
                print(f"  ... and {len(failed_games) - 10} more")

        print(f"\nprocessed {len(games_to_process) - len(failed_games)}/{len(games_to_process)} games")
        print(f"saved to {self.output_file}")

        if os.path.exists(self.progress_file):
            os.remove(self.progress_file)
            print(f"removed progress file")

        return True

    def save_intermediate_results(self, boxscore_list):
        if boxscore_list:
            df = pd.concat(boxscore_list, ignore_index=True)
            df.to_csv(self.output_file, index=False)
        self.save_progress()


def main():
    print("=" * 60)
    print("nba boxscore fetcher")
    print("=" * 60)

    season = input("\nenter season (e.g., 2023-24): ").strip()
    if not season:
        print("invalid season")
        return
    
    start_date = None
    fetcher_temp = boxscore_fetcher(season)
    if fetcher_temp.is_live:
        start_date_input = input("enter start date (MM/DD/YYYY) or press enter for all: ").strip()
        if start_date_input:
            try:
                start_date = start_date_input
                print(f"will fetch from {start_date}")
            except:
                print("invalid date, fetching all")
    
    fetcher = boxscore_fetcher(season, start_date=start_date)

    if fetcher.is_live:
        print(f"\nlive mode: current season ({season})")
        print(f"   using live nba api")
        print(f"   reading from schedule csv")
        if start_date:
            print(f"   from {start_date} onwards")
        print(f"   output: ../data/live/nba_boxscores_{season}.csv\n")
    else:
        print(f"\nhistorical mode: past season ({season})")
        print(f"   using standard nba stats api")
        print(f"   output: ../data/historical/nba_boxscores_{season}.csv\n")

    try:
        status, games_in_csv, total_games = fetcher.check_completion_status()

        if status == 'complete':
            print(f"\nall done for {season}")
            print(f"  - all {total_games} games fetched")
            print(f"\nfile: {fetcher.output_file}")
            return

        print(f"\nstarting fetch for {season}...")
        print("this might take a while\n")
        completed = fetcher.fetch_all_boxscores()

    except KeyboardInterrupt:
        print("\n\ninterrupted. progress saved.")
        print("run again to continue")
    except Exception as e:
        print(f"\n\nerror: {str(e)}")
        print("progress saved")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
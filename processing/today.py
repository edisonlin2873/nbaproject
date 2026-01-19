import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import sys

script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)
from featureengineer import NBAFeatureEngineer

class TodaysGamePreparation:
    def __init__(self, target_date=None):
        self.target_date = pd.to_datetime(target_date) if target_date else pd.Timestamp.now()
        self.engineer = NBAFeatureEngineer()
        self.schedule_path = '../data/current/nba_schedule_current_season.csv'
        
    def get_todays_games(self):
        print(f" Finding games for {self.target_date.date()}...")
        
        if not os.path.exists(self.schedule_path):
            raise FileNotFoundError(f"Schedule not found at {self.schedule_path}")
        
        schedule = pd.read_csv(self.schedule_path)
        schedule['date'] = pd.to_datetime(schedule['date'], utc=True)
        
        todays_games = schedule[schedule['date'].dt.date == self.target_date.date()]
        
        print(f"   Found {len(todays_games)} games scheduled for today")
        
        if len(todays_games) == 0:
            print(f"    No games scheduled for {self.target_date.date()}")
            return pd.DataFrame()
        
        return todays_games
    
    def prepare_todays_features(self):
        print("=" * 60)
        print(" PREPARING TODAY'S GAMES FOR PREDICTION")
        print("=" * 60)
        
        todays_schedule = self.get_todays_games()
        
        if todays_schedule.empty:
            return None
        print("\n Loading historical data and calculating team stats...")
        self.engineer.load_data()
        
        team_stats = self.engineer.aggregate_team_game_stats(self.engineer.all_boxscores)
        team_stats = self.engineer.merge_with_game_info(team_stats)
        team_stats = self.engineer.calculate_rolling_stats(team_stats, windows=[5, 10])
        team_stats = self.engineer.calculate_rest_days(team_stats)
        
        print(f"    Calculated stats for {len(team_stats['TEAM_ID'].unique())} teams")
        
        print(f"\n Creating features for {len(todays_schedule)} games...")
        
        todays_features = []
        
        for _, game in todays_schedule.iterrows():
            game_id = game['game_id']
            home_team_id = game.get('home_team_id') or game.get('homeTeamId')
            away_team_id = game.get('away_team_id') or game.get('awayTeamId')
            game_date = game['date']
            if pd.api.types.is_datetime64_any_dtype(type(game_date)):
                if game_date.tz is None:
                    game_date = pd.to_datetime(game_date).tz_localize('UTC')
                else:
                    game_date = game_date.tz_convert('UTC') if game_date.tz != pd.UTC else game_date
            else:
                game_date = pd.to_datetime(game_date, utc=True)
            

            home_recent = team_stats[
                (team_stats['TEAM_ID'] == home_team_id) & 
                (team_stats['gameDate'] < game_date)
            ].sort_values('gameDate').tail(1)
            
            away_recent = team_stats[
                (team_stats['TEAM_ID'] == away_team_id) & 
                (team_stats['gameDate'] < game_date)
            ].sort_values('gameDate').tail(1)
            
            if home_recent.empty or away_recent.empty:
                print(f"    Skipping game {game_id} - insufficient data")
                continue
            
            home_row = home_recent.iloc[0]
            away_row = away_recent.iloc[0]
        
            features = {
                'game_id': game_id,
                'game_date': game_date,
                'home_team_id': home_team_id,
                'away_team_id': away_team_id,
            }
            
    
            for col in home_row.index:
                if col.endswith(('_L5', '_L10', '_SEASON', 'days_rest', 'is_back_to_back')):
                    features[f'home_{col}'] = home_row[col]
            for stat in ['PTS', 'REB', 'AST', 'STL', 'BLK', 'TO', 'FG_PCT', 'FG3_PCT', 'GAME_RATING']:
                if stat in home_row.index:
                    features[f'home_{stat}'] = home_row[stat]
            for col in away_row.index:
                if col.endswith(('_L5', '_L10', '_SEASON', 'days_rest', 'is_back_to_back')):
                    features[f'away_{col}'] = away_row[col]
            
            for stat in ['PTS', 'REB', 'AST', 'STL', 'BLK', 'TO', 'FG_PCT', 'FG3_PCT', 'GAME_RATING']:
                if stat in away_row.index:
                    features[f'away_{stat}'] = away_row[stat]
            
            diff_stats = ['PTS_L5', 'PTS_L10', 'GAME_RATING_L5', 'GAME_RATING_L10', 
                         'FG_PCT_L5', 'TS_PCT_L5', 'days_rest']
            
            for stat in diff_stats:
                home_val = features.get(f'home_{stat}', 0)
                away_val = features.get(f'away_{stat}', 0)
                features[f'diff_{stat}'] = home_val - away_val
            
            todays_features.append(features)
            print(f"    Prepared features for game {game_id}")
        
        if not todays_features:
            print("    No games could be prepared")
            return None
        
        todays_df = pd.DataFrame(todays_features)
        
        numeric_cols = todays_df.select_dtypes(include=[np.number]).columns
        todays_df[numeric_cols] = todays_df[numeric_cols].fillna(0)
        
        output_path = '../data/predictions/todays_games_features.csv'
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        todays_df.to_csv(output_path, index=False)
        
        print("\n" + "=" * 60)
        print(" TODAY'S GAMES PREPARED")
        print("=" * 60)
        print(f" Prepared {len(todays_df)} games")
        print(f" Saved to: {output_path}")
        print(f"\n Next step: Run predictions with:")
        print(f"   python model1.py --mode predict --predict-file {output_path}")
        
        return todays_df

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Prepare features for today\'s games')
    parser.add_argument('--date', type=str, help='Date to predict (YYYY-MM-DD), default=today')
    
    args = parser.parse_args()
    
    prep = TodaysGamePreparation(target_date=args.date)
    todays_features = prep.prepare_todays_features()
    
    if todays_features is not None:
        print("\n Games prepared:")
        print(todays_features[['game_id', 'home_team_id', 'away_team_id']])
if __name__ == "__main__":
    main()
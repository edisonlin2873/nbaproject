import pandas as pd
import numpy as np
from nba_api.stats.endpoints import scoreboardv2
from nba_api.live.nba.endpoints import scoreboard
import time
from datetime import datetime
import os

class RegulationPeriodsUpdater:
    def __init__(self, games_csv_path='../data/historical/Games.csv'):
        self.games_csv_path = games_csv_path
        self.games_df = None
        self.current_season_start_year = 2025  
        
    def load_games(self):

        print(f"📂 Loading games from {self.games_csv_path}...")
        
        self.games_df = pd.read_csv(self.games_csv_path, low_memory=False)
        
        self.games_df['gameDate'] = pd.to_datetime(self.games_df['gameDate'], format='mixed', utc=True)
        
        print(f"   ✅ Loaded {len(self.games_df)} games")
        print(f"   📅 Date range: {self.games_df['gameDate'].min()} to {self.games_df['gameDate'].max()}")
        
        return self.games_df
    
    def get_periods_from_scoreboardv2(self, game_date):
       
        try:

            date_str = game_date.strftime('%m/%d/%Y')
            
            board = scoreboardv2.ScoreboardV2(
                game_date=date_str,
                league_id='00',
                day_offset=0
            )
            
            game_header = board.game_header.get_data_frame()
            
            periods_map = {}
            
            for _, game in game_header.iterrows():
                game_id = str(game['GAME_ID'])
                live_period = game['LIVE_PERIOD']
                

                if pd.isna(live_period) or live_period == 0:
                    periods = 4
                else:
                    periods = int(live_period)
                
                periods_map[game_id] = periods
            
            return periods_map
            
        except Exception as e:
            print(f"      ⚠️ ScoreboardV2 error for {game_date}: {e}")
            return {}
    
    def get_periods_from_live_api(self, game_date):

        try:
            board = scoreboard.ScoreBoard()
            
            games_data = board.games.get_dict()
            
            periods_map = {}
            
            for game in games_data:
                game_id = str(game.get('gameId', ''))
                period = game.get('period', 4) 
                

                periods_map[game_id] = period
            
            return periods_map
            
        except Exception as e:
            print(f"      ⚠️ Live API error for {game_date}: {e}")
            return {}
    
    def determine_api_to_use(self, game_date):
        game_year = game_date.year
        if game_year >= self.current_season_start_year:
            return 'live'
        else:
            return 'scoreboardv2'
    
    def add_regulation_periods_column(self):
        print("\n" + "="*60)
        print("🏀 ADDING REGULATION PERIODS TO GAMES")
        print("="*60)
        
        self.games_df['regulationPeriods'] = 4 
        dates_groups = self.games_df.groupby(self.games_df['gameDate'].dt.date)
        
        total_dates = len(dates_groups)
        processed_dates = 0
        total_games_updated = 0
        
        for date, date_games in dates_groups:
            date_dt = datetime.combine(date, datetime.min.time())
            api_type = self.determine_api_to_use(date_dt)
            
            print(f"\n Processing {date} ({len(date_games)} games) - Using {api_type.upper()}")
            
            if api_type == 'live':
                periods_map = self.get_periods_from_live_api(date_dt)
            else:
                periods_map = self.get_periods_from_scoreboardv2(date_dt)
            for idx, game in date_games.iterrows():
                game_id = str(game['gameId'])
                
                if game_id in periods_map:
                    periods = periods_map[game_id]
                    self.games_df.at[idx, 'regulationPeriods'] = periods
                    
                    if periods > 4:
                        ot_label = f"{periods-4}OT"
                        print(f"   ⏱️  Game {game_id}: {periods} periods ({ot_label})")
                    
                    total_games_updated += 1
                else:
                    print(f"   ⚠️  Game {game_id}: Not found in API response, using default (4)")
            
            processed_dates += 1
            
            time.sleep(0.6) 
            if processed_dates % 10 == 0:
                print(f"\n   Progress: {processed_dates}/{total_dates} dates ({processed_dates/total_dates*100:.1f}%)")
        
        print("\n" + "="*60)
        print("✅ REGULATION PERIODS ADDED SUCCESSFULLY")
        print("="*60)
        print(f"\n📊 Statistics:")
        print(f"   Total games: {len(self.games_df)}")
        print(f"   Games updated: {total_games_updated}")
        print(f"   Regulation games (4 periods): {(self.games_df['regulationPeriods'] == 4).sum()}")
        print(f"   Overtime games (5+ periods): {(self.games_df['regulationPeriods'] > 4).sum()}")
        print(f"   Overtime rate: {(self.games_df['regulationPeriods'] > 4).mean()*100:.2f}%")
        
        if (self.games_df['regulationPeriods'] > 4).any():
            print(f"\n⏱️  Overtime games breakdown:")
            overtime_counts = self.games_df[self.games_df['regulationPeriods'] > 4]['regulationPeriods'].value_counts().sort_index()
            for periods, count in overtime_counts.items():
                ot_num = periods - 4
                print(f"   {ot_num}OT ({periods} periods): {count} games")
        
        return self.games_df
    
    def save_updated_games(self, output_path=None):
        """Save the updated dataframe back to CSV"""
        if output_path is None:
            output_path = self.games_csv_path
        
        backup_path = self.games_csv_path.replace('.csv', '_backup.csv')
        if os.path.exists(self.games_csv_path) and not os.path.exists(backup_path):
            print(f"\n💾 Creating backup at {backup_path}")
            import shutil
            shutil.copy2(self.games_csv_path, backup_path)
        
        self.games_df.to_csv(output_path, index=False)
        print(f"✅ Saved updated games to {output_path}")
        
        return output_path


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Add regulation periods to Games.csv')
    parser.add_argument('--input', type=str, default='../data/historical/Games.csv',
                       help='Path to Games.csv file')
    parser.add_argument('--output', type=str, default=None,
                       help='Output path (default: overwrites input with backup)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Process but do not save results')
    
    args = parser.parse_args()
    
    updater = RegulationPeriodsUpdater(games_csv_path=args.input)
    updater.load_games()
    updated_df = updater.add_regulation_periods_column()
    if not args.dry_run:
        output_path = args.output if args.output else args.input
        updater.save_updated_games(output_path)
    else:
        print("\n🔍 DRY RUN - No files modified")
    
    print("\n📋 Sample of updated data:")
    sample_cols = ['gameId', 'gameDate', 'hometeamName', 'awayteamName', 
                   'homeScore', 'awayScore', 'regulationPeriods']
    if all(col in updated_df.columns for col in sample_cols):
        print(updated_df[sample_cols].head(10))
    
    ot_games = updated_df[updated_df['regulationPeriods'] > 4]
    if not ot_games.empty:
        print(f"\n⏱️  Sample of overtime games:")
        print(ot_games[sample_cols].head(5))


if __name__ == "__main__":
    main()
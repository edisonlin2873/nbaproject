
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

class NBAFeatureEngineer:
    def __init__(self, include_live=True):
        self.data_path = '../data'
        self.games_df = None
        self.include_live = include_live
        self.all_boxscores = None
        
    def load_data(self):
        """Load all necessary data files"""
        print(" Loading data files...")
        
     
        games_path = f'{self.data_path}/historical/Games.csv'
        if os.path.exists(games_path):
            self.games_df = pd.read_csv(games_path, dtype={
                'gameSubLabel': 'str', 'gameLabel': 'str'})
            self.games_df['gameDate'] = pd.to_datetime(self.games_df['gameDate'], format='ISO8601', utc=True)
            print(f"   ✅ Games.csv: {len(self.games_df)} games")
        else:
            raise FileNotFoundError(f"Games.csv not found at {games_path}")
        
      
        all_boxscore_dfs = []
        
     
        print("\nLoading historical boxscores...")
        historical_path = f'{self.data_path}/historical'
        
        if os.path.exists(historical_path):
            for filename in os.listdir(historical_path):
                if filename.startswith('nba_boxscores_') and filename.endswith('.csv'):
                    season = filename.replace('nba_boxscores_', '').replace('.csv', '')
                    file_path = os.path.join(historical_path, filename)
                    
                    try:
                        df = pd.read_csv(file_path)
                        all_boxscore_dfs.append(df)
                        print(f"   ✅ {season}: {len(df)} records")
                    except Exception as e:
                        print(f"   ⚠️  Error loading {filename}: {e}")
        else:
            print(f"    Historical folder not found: {historical_path}")
        

        if self.include_live:
            print("\nLoading live boxscores...")
            live_path = f'{self.data_path}/live'
            
            if os.path.exists(live_path):
                for filename in os.listdir(live_path):
                    if filename.startswith('nba_boxscores_') and filename.endswith('.csv'):
                        season = filename.replace('nba_boxscores_', '').replace('.csv', '')
                        file_path = os.path.join(live_path, filename)
                        
                        try:
                            df = pd.read_csv(file_path)
                            all_boxscore_dfs.append(df)
                            print(f"   ✅ {season}: {len(df)} records")
                        except Exception as e:
                            print(f"   ⚠️  Error loading {filename}: {e}")
            else:
                print(f"   ⚠️  Live folder not found: {live_path}")
        

        if all_boxscore_dfs:
            self.all_boxscores = pd.concat(all_boxscore_dfs, ignore_index=True)
            print(f"\n   ✅ TOTAL: Combined {len(all_boxscore_dfs)} files with {len(self.all_boxscores)} total records")
        else:
            raise ValueError("No boxscore data available - no files found in historical or live folders")
    
    def calculate_game_rating(self, stats):
  
        rating = (
            stats['PTS'] +
            0.4 * stats['FGM'] -
            0.7 * stats['FGA'] -
            0.4 * (stats['FTA'] - stats['FTM']) +
            0.7 * stats['OREB'] +
            0.3 * stats['DREB'] +
            stats['STL'] +
            0.7 * stats['AST'] +
            0.7 * stats['BLK'] -
            0.4 * stats['PF'] -
            stats['TO']
        )
        return rating
    
    def aggregate_team_game_stats(self, boxscores_df):
        """
        Aggregate player-level stats to team-game level
        Returns: DataFrame with one row per team per game
        """
        print("\n📊 Aggregating player stats to team level...")
        
   
        team_stats = boxscores_df.groupby(['GAME_ID', 'TEAM_ID']).agg({
            'PTS': 'sum',
            'FGM': 'sum',
            'FGA': 'sum',
            'FG3M': 'sum',
            'FG3A': 'sum',
            'FTM': 'sum',
            'FTA': 'sum',
            'OREB': 'sum',
            'DREB': 'sum',
            'REB': 'sum',
            'AST': 'sum',
            'STL': 'sum',
            'BLK': 'sum',
            'TO': 'sum',
            'PF': 'sum',
        }).reset_index()
        
        team_stats['FG_PCT'] = team_stats['FGM'] / team_stats['FGA'].replace(0, np.nan)
        team_stats['FG3_PCT'] = team_stats['FG3M'] / team_stats['FG3A'].replace(0, np.nan)
        team_stats['FT_PCT'] = team_stats['FTM'] / team_stats['FTA'].replace(0, np.nan)
        
        team_stats['EFG_PCT'] = (team_stats['FGM'] + 0.5 * team_stats['FG3M']) / team_stats['FGA'].replace(0, np.nan)
        team_stats['TS_PCT'] = team_stats['PTS'] / (2 * (team_stats['FGA'] + 0.44 * team_stats['FTA'])).replace(0, np.nan)
        
        team_stats['GAME_RATING'] = self.calculate_game_rating(team_stats)
        
        print(f"   ✅ Aggregated to {len(team_stats)} team-game records")
        
        return team_stats
    
    def merge_with_game_info(self, team_stats):
        print("\n🔗 Merging with game metadata...")
        games_cols = self.games_df.columns.tolist()
        print(f"   Games.csv columns: {games_cols[:5]}")

        game_id_col = 'gameId'
        home_team_col = 'hometeamId'
        away_team_col = 'awayteamId'
        merged = team_stats.merge(
            self.games_df[[game_id_col, 'gameDate', home_team_col, away_team_col]],
            left_on='GAME_ID',
            right_on=game_id_col,
            how='left'
        )

        merged['is_home'] = merged['TEAM_ID'] == merged[home_team_col]
        merged['opponent_id'] = merged.apply(
            lambda x: x[away_team_col] if x['is_home'] else x[home_team_col],
            axis=1
        )
        
        merged = merged.sort_values('gameDate')
        
        print(f"   ✅ Merged {len(merged)} records with game info")
        print(f"   Date range: {merged['gameDate'].min()} to {merged['gameDate'].max()}")
        
        return merged
    
    def calculate_rolling_stats(self, team_games, windows=[5, 10]):

        print("\n📈 Calculating rolling averages...")
        

        team_games = team_games[team_games['gameDate'].notna()].copy()
        

        rolling_stats = ['PTS', 'REB', 'AST', 'STL', 'BLK', 'TO', 'FG_PCT', 
                        'FG3_PCT', 'FT_PCT', 'EFG_PCT', 'TS_PCT', 'GAME_RATING']
        
        all_teams = []
        
        for team_id, team_data in team_games.groupby('TEAM_ID'):
            team_data = team_data.sort_values('gameDate').copy()
            
            for window in windows:
                for stat in rolling_stats:
                    col_name = f'{stat}_L{window}'
                    team_data[col_name] = team_data[stat].rolling(
                        window=window, 
                        min_periods=1
                    ).mean().shift(1)
            
           
            for stat in rolling_stats:
                team_data[f'{stat}_SEASON'] = team_data[stat].expanding().mean()
            
            all_teams.append(team_data)
        
        result = pd.concat(all_teams, ignore_index=True)
        print(f"   ✅ Calculated rolling stats for {len(result)} records")
        
        return result
    
    def calculate_rest_days(self, team_games):

        print("\n😴 Calculating rest days...")
        team_games = team_games[team_games['gameDate'].notna()].copy()
        
        all_teams = []
        
        for team_id, team_data in team_games.groupby('TEAM_ID'):
            team_data = team_data.sort_values('gameDate').copy()
            

            team_data['days_rest'] = team_data['gameDate'].diff().dt.days
            
            team_data['days_rest'] = team_data['days_rest'].fillna(3)
            
            team_data['is_back_to_back'] = (team_data['days_rest'] <= 1).astype(int)
            
            all_teams.append(team_data)
        
        result = pd.concat(all_teams, ignore_index=True)
        print(f"   ✅ Calculated rest days")
        
        return result
    
    def create_matchup_features(self, team_games):
        print("\n⚔️  Creating matchup features...")
        
        games_list = []
        
        for game_id, game_data in team_games.groupby('GAME_ID'):
            if len(game_data) != 2:
                continue
            
            home_team = game_data[game_data['is_home'] == True]
            away_team = game_data[game_data['is_home'] == False]
            
            if len(home_team) == 0 or len(away_team) == 0:
                continue
            
            home_row = home_team.iloc[0]
            away_row = away_team.iloc[0]
            
            matchup = {
                'game_id': game_id,
                'game_date': home_row['gameDate'],
                'home_team_id': home_row['TEAM_ID'],
                'away_team_id': away_row['TEAM_ID'],
            }
            for col in home_row.index:
                if col.endswith(('_L5', '_L10', '_SEASON')):
                    matchup[f'home_{col}'] = home_row[col]
            

            if 'days_rest' in home_row.index:
                matchup['home_days_rest'] = home_row['days_rest']
            if 'is_back_to_back' in home_row.index:
                matchup['home_is_back_to_back'] = home_row['is_back_to_back']
            
            for col in away_row.index:
                if col.endswith(('_L5', '_L10', '_SEASON')):
                    matchup[f'away_{col}'] = away_row[col]
            
    
            if 'days_rest' in away_row.index:
                matchup['away_days_rest'] = away_row['days_rest']
            if 'is_back_to_back' in away_row.index:
                matchup['away_is_back_to_back'] = away_row['is_back_to_back']
            
            diff_stats = ['PTS_L5', 'PTS_L10', 'GAME_RATING_L5', 'GAME_RATING_L10', 
                         'FG_PCT_L5', 'TS_PCT_L5', 'days_rest']
            
            for stat in diff_stats:
                home_val = matchup.get(f'home_{stat}', 0)
                away_val = matchup.get(f'away_{stat}', 0)
                matchup[f'diff_{stat}'] = home_val - away_val
            matchup['home_score'] = home_row['PTS']
            matchup['away_score'] = away_row['PTS']
            matchup['home_win'] = int(home_row['PTS'] > away_row['PTS'])
            matchup['point_differential'] = home_row['PTS'] - away_row['PTS']
            
            games_list.append(matchup)
        
        result = pd.DataFrame(games_list)
        print(f"   ✅ Created {len(result)} matchup records")
        
        return result
    
    def prepare_features(self, for_prediction=False):
    
        print("=" * 60)
        print("🏀 NBA FEATURE PREPARATION FOR XGBOOST")
        print("=" * 60)
        
        self.load_data()
        
        team_stats = self.aggregate_team_game_stats(self.all_boxscores)
        
        team_stats = self.merge_with_game_info(team_stats)
        team_stats = self.calculate_rolling_stats(team_stats, windows=[5, 10])
        
        team_stats = self.calculate_rest_days(team_stats)
        
        features_df = self.create_matchup_features(team_stats)
        print("\n🔧 Handling missing values...")
        numeric_cols = features_df.select_dtypes(include=[np.number]).columns
        features_df[numeric_cols] = features_df[numeric_cols].fillna(0)

        output_path = f'{self.data_path}/processed/training_features.csv'
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        features_df.to_csv(output_path, index=False)
        
        print("\n" + "=" * 60)
        print("✅ FEATURE PREPARATION COMPLETE")
        print("=" * 60)
        print(f"📊 Final dataset shape: {features_df.shape}")
        print(f"📁 Saved to: {output_path}")
        print(f"\nFeature columns: {len([col for col in features_df.columns if col.startswith(('home_', 'away_', 'diff_'))])}")
        print(f"Target variable: home_win, point_differential")
        
        if 'game_date' in features_df.columns and not features_df['game_date'].isna().all():
            print(f"Date range: {features_df['game_date'].min()} to {features_df['game_date'].max()}")
        
        return features_df

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Prepare NBA features for XGBoost')
    parser.add_argument('--include-live', action='store_true', default=True,
                       help='Include live season data (default: True)')
    parser.add_argument('--no-live', dest='include_live', action='store_false',
                       help='Exclude live season data')
    
    args = parser.parse_args()
    
    engineer = NBAFeatureEngineer(include_live=args.include_live)
    
    print(f"\n🔧 Configuration:")
    print(f"   Include live data: {args.include_live}")
    
    features = engineer.prepare_features()
    
    print("\n📋 Sample of prepared features:")
    print(features[['game_id', 'game_date', 'home_team_id', 'away_team_id', 'home_PTS_L5', 'away_PTS_L5']].head())
    
    print("\n📈 Feature summary:")
    print(features.describe())
    print(features[features.home_days_rest>10])
if __name__ == "__main__":
    main()
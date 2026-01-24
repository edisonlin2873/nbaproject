import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from io import StringIO
import numpy as np

class stats_analyzer:
    def __init__(self):
        self.df = None
        self.available_players = []
        
    def load_data(self, file_content):
        try:
            self.df = pd.read_csv(StringIO(file_content))
            self.df = self.df[self.df['MIN'].notna() & (self.df['MIN'] != '')]
            self.df['MIN_NUMERIC'] = self.df['MIN'].apply(self._minutes_to_float)
            numeric_cols = ['PTS', 'REB', 'AST', 'STL', 'BLK', 'TO', 'FGM', 'FGA', 'FG3M', 'FG3A', 'FTM', 'FTA']
            for col in numeric_cols:
                self.df[col] = pd.to_numeric(self.df[col], errors='coerce')
            
            self.available_players = sorted(self.df['PLAYER_NAME'].unique())
            return True
        except Exception as e:
            print(f"error loading data: {e}")
            return False
    
    def _minutes_to_float(self, min_str):
        if pd.isna(min_str) or min_str == '':
            return 0
        try:
            if ':' in str(min_str):
                parts = str(min_str).split(':')
                return float(parts[0]) + float(parts[1])/60
            else:
                return float(min_str)
        except:
            return 0
    
    def get_player_stats(self, player_name, metric):
        player_data = self.df[self.df['PLAYER_NAME'] == player_name].copy()
        
        if metric == 'PTS':
            return player_data[['GAME_ID', 'PTS']].rename(columns={'PTS': 'Value'})
        elif metric == 'REB':
            return player_data[['GAME_ID', 'REB']].rename(columns={'REB': 'Value'})
        elif metric == 'AST':
            return player_data[['GAME_ID', 'AST']].rename(columns={'AST': 'Value'})
        elif metric == 'STL':
            return player_data[['GAME_ID', 'STL']].rename(columns={'STL': 'Value'})
        elif metric == 'BLK':
            return player_data[['GAME_ID', 'BLK']].rename(columns={'BLK': 'Value'})
        elif metric == 'FG_PCT':
            player_data['FG_PCT'] = (player_data['FGM'] / player_data['FGA'] * 100).fillna(0)
            return player_data[['GAME_ID', 'FG_PCT']].rename(columns={'FG_PCT': 'Value'})
        elif metric == 'MIN':
            return player_data[['GAME_ID', 'MIN_NUMERIC']].rename(columns={'MIN_NUMERIC': 'Value'})
        else:
            return None
    
    def plot_player_metric(self, player_name, metric, metric_name):
        stats = self.get_player_stats(player_name, metric)
        if stats is None or stats.empty:
            print(f"no data for {player_name}")
            return
        
        plt.figure(figsize=(12, 6))
        
        games = list(range(1, len(stats) + 1))
        values = stats['Value'].values
        
        plt.plot(games, values, marker='o', linewidth=2, markersize=8)
        plt.fill_between(games, values, alpha=0.3)
        
        plt.title(f'{player_name} - {metric_name} per game', fontsize=16, fontweight='bold')
        plt.xlabel('game number', fontsize=12)
        plt.ylabel(metric_name, fontsize=12)
        plt.grid(True, alpha=0.3)
        
        avg_value = np.mean(values)
        plt.axhline(y=avg_value, color='red', linestyle='--', alpha=0.7, 
                   label=f'average: {avg_value:.1f}')
        plt.legend()
        
        plt.tight_layout()
        plt.show()
        
        print(f"\n{metric_name} summary for {player_name}:")
        print(f"games played: {len(stats)}")
        print(f"average: {avg_value:.1f}")
        print(f"highest: {np.max(values):.1f}")
        print(f"lowest: {np.min(values):.1f}")
    
    def compare_players(self, player_names, metric, metric_name):
        plt.figure(figsize=(14, 8))
        
        for player_name in player_names:
            stats = self.get_player_stats(player_name, metric)
            if stats is not None and not stats.empty:
                games = list(range(1, len(stats) + 1))
                values = stats['Value'].values
                plt.plot(games, values, marker='o', linewidth=2, markersize=6, label=player_name)
        
        plt.title(f'player comparison - {metric_name}', fontsize=16, fontweight='bold')
        plt.xlabel('game number', fontsize=12)
        plt.ylabel(metric_name, fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.tight_layout()
        plt.show()
    
    def show_available_players(self):
        print("\navailable players:")
        for i, player in enumerate(self.available_players, 1):
            print(f"{i:2d}. {player}")
    
    def show_team_summary(self):
        if self.df is None:
            return
            
        team_stats = self.df.groupby(['TEAM_ABBREVIATION', 'PLAYER_NAME']).agg({
            'PTS': ['mean', 'max', 'count'],
            'REB': 'mean',
            'AST': 'mean',
            'MIN_NUMERIC': 'mean'
        }).round(1)
        
        team_stats.columns = ['PPG', 'High Score', 'Games', 'RPG', 'APG', 'MPG']
        print("\nteam player averages:")
        print(team_stats.sort_values('PPG', ascending=False).head(20))

def main():
    analyzer = stats_analyzer()
    
    print("nba boxscore analyzer")
    print("=" * 50)
    
    try:
        with open('nba_boxscores_2024-25.csv', 'r', encoding='utf-8') as file:
            file_content = file.read()
    except UnicodeDecodeError:
        with open('nba_boxscores_2024-25.csv', 'r', encoding='latin-1') as file:
            file_content = file.read()
    
    if analyzer.load_data(file_content):
        print("data loaded")
        print(f"total games: {analyzer.df['GAME_ID'].nunique()}")
        print(f"total player entries: {len(analyzer.df)}")
        
        while True:
            print("\n" + "="*50)
            print("nba stats analyzer menu")
            print("="*50)
            print("1. view points per game for a player")
            print("2. view rebounds per game for a player")
            print("3. view assists per game for a player")
            print("4. view shooting percentage for a player")
            print("5. view minutes per game for a player")
            print("6. compare multiple players")
            print("7. show available players")
            print("8. show team summary")
            print("9. exit")
            
            choice = input("\nenter choice (1-9): ").strip()
            
            if choice == '1':
                analyzer.show_available_players()
                player = input("\nenter player name: ").strip()
                if player in analyzer.available_players:
                    analyzer.plot_player_metric(player, 'PTS', 'Points')
                else:
                    print("player not found")
            
            elif choice == '2':
                analyzer.show_available_players()
                player = input("\nenter player name: ").strip()
                if player in analyzer.available_players:
                    analyzer.plot_player_metric(player, 'REB', 'Rebounds')
                else:
                    print("player not found")
            
            elif choice == '3':
                analyzer.show_available_players()
                player = input("\nenter player name: ").strip()
                if player in analyzer.available_players:
                    analyzer.plot_player_metric(player, 'AST', 'Assists')
                else:
                    print("player not found")
            
            elif choice == '4':
                analyzer.show_available_players()
                player = input("\nenter player name: ").strip()
                if player in analyzer.available_players:
                    analyzer.plot_player_metric(player, 'FG_PCT', 'Field Goal %')
                else:
                    print("player not found")
            
            elif choice == '5':
                analyzer.show_available_players()
                player = input("\nenter player name: ").strip()
                if player in analyzer.available_players:
                    analyzer.plot_player_metric(player, 'MIN', 'Minutes')
                else:
                    print("player not found")
            
            elif choice == '6':
                analyzer.show_available_players()
                players_input = input("\nenter player names (comma-separated): ").strip()
                players = [p.strip() for p in players_input.split(',')]
                
                print("\navailable metrics:")
                print("1. points")
                print("2. rebounds") 
                print("3. assists")
                print("4. field goal %")
                print("5. minutes")
                
                metric_choice = input("choose metric (1-5): ").strip()
                metrics = {'1': ('PTS', 'Points'), '2': ('REB', 'Rebounds'), 
                         '3': ('AST', 'Assists'), '4': ('FG_PCT', 'Field Goal %'),
                         '5': ('MIN', 'Minutes')}
                
                if metric_choice in metrics:
                    metric, metric_name = metrics[metric_choice]
                    analyzer.compare_players(players, metric, metric_name)
                else:
                    print("invalid metric")
            
            elif choice == '7':
                analyzer.show_available_players()
            
            elif choice == '8':
                analyzer.show_team_summary()
            
            elif choice == '9':
                print("goodbye")
                break
            
            else:
                print("invalid choice")

if __name__ == "__main__":
    plt.style.use('default')
    sns.set_palette("husl")
    
    main()


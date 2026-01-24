from nba_api.stats.endpoints import commonteamroster
from nba_api.stats.static import teams
import pandas as pd
import time
import os

def get_current_season_rosters(season):
    print(f"fetching {season} nba rosters")
    print("=" * 40)
    
    all_teams = teams.get_teams()
    all_rosters = []
    
    successful_teams = 0
    failed_teams = 0
    
    for team in all_teams:
        team_id = team['id']
        team_abbr = team['abbreviation']
        team_name = team['full_name']
        
        try:
            print(f"fetching {team_abbr} roster...", end=" ")
            
            time.sleep(0.6)
            
            roster_data = commonteamroster.CommonTeamRoster(
                team_id=team_id,
                season=season
            )
            roster_df = roster_data.get_data_frames()[0]
            
            roster_df['team_id'] = team_id
            roster_df['team_abbreviation'] = team_abbr
            roster_df['team_name'] = team_name
            roster_df['season'] = season
            
            all_rosters.append(roster_df)
            successful_teams += 1
            print(f"ok {len(roster_df)} players")
            
        except Exception as e:
            failed_teams += 1
            print(f"error: {str(e)}")
            empty_roster = pd.DataFrame({
                'team_id': [team_id],
                'team_abbreviation': [team_abbr],
                'team_name': [team_name],
                'season': [season],
                'PLAYER': ['roster not available'],
                'PLAYER_ID': [0],
                'NUM': [''],
                'POSITION': [''],
                'HEIGHT': [''],
                'WEIGHT': [''],
                'BIRTH_DATE': [''],
                'AGE': [''],
                'EXP': [''],
                'SCHOOL': ['']
            })
            all_rosters.append(empty_roster)
    
    if all_rosters:
        combined_rosters = pd.concat(all_rosters, ignore_index=True)
        
        os.makedirs('../data/current', exist_ok=True)
        
        file_path = f'../data/current/team_rosters_{season}.csv'
        combined_rosters.to_csv(file_path, index=False)
        
        print("\n" + "=" * 40)
        print("roster collection summary")
        print("=" * 40)
        print(f"successful teams: {successful_teams}")
        print(f"failed teams: {failed_teams}")
        print(f"total players: {len(combined_rosters)}")
        print(f"saved to: {file_path}")
        
        teams_with_data = combined_rosters[combined_rosters['PLAYER'] != 'roster not available']['team_abbreviation'].unique()
        print(f"teams with data: {', '.join(teams_with_data[:10])}{'...' if len(teams_with_data) > 10 else ''}")
        
        return combined_rosters
    else:
        print("no roster data collected")
        return pd.DataFrame()

def display_roster_preview(rosters_df):
    if rosters_df.empty:
        print("no data to display")
        return
    
    print("\n" + "=" * 50)
    print("roster data preview")
    print("=" * 50)
    
    sample_teams = rosters_df['team_abbreviation'].unique()[:3]
    
    for team in sample_teams:
        team_players = rosters_df[rosters_df['team_abbreviation'] == team]
        if len(team_players) > 1:
            print(f"\n{team}:")
            for _, player in team_players.head(3).iterrows():
                if player['PLAYER'] != 'roster not available':
                    print(f"  • {player['PLAYER']} ({player['POSITION']}) - #{player['NUM']}")

def main():
    try:
        season = input("enter season (format YYYY-YY): ")
        rosters = get_current_season_rosters(season)
        
        display_roster_preview(rosters)
        
        print("\nnext steps:")
        print(f"1. review team_rosters_{season}.csv")
        print("2. update with rookie projections when available")
        print("3. use for team strength calculations")
        
    except Exception as e:
        print(f"error: {str(e)}")
        print("make sure nba_api is installed: pip install nba_api")

if __name__ == "__main__":
    main()

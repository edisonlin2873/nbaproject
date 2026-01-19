import pandas as pd
import re

def reformat_espn_projections(input_file='../data/current/Book2.csv', output_file='../data/current/espn_projections_formatted.csv'):

    print("📊 Reformatting ESPN Projections CSV...")
    print(f"   Input: {input_file}")
    

    df_raw = pd.read_csv(input_file, header=None)
    
    print(f"\n🔍 Analyzing CSV structure...")
    print(f"   Total rows: {len(df_raw)}")
    print(f"\nFirst 20 rows:")
    print(df_raw.head(20))
    
    players_data = []
    current_player = None
    found_headshot = False  
    
    for idx, row in df_raw.iterrows():

        row_data = [str(cell).strip() if pd.notna(cell) else '' for cell in row]
        

        if idx < 30:  
            print(f"\nRow {idx}: {row_data[:5]}") 
        
 
        if row_data[0] == 'Rank':
            continue

        if 'Headshot' in row_data[1]:
            found_headshot = True
            continue
        
        if found_headshot and row_data[0] in ['', 'nan'] and row_data[1]:
            potential_name = row_data[1]
            
            if potential_name and potential_name not in ['Player', 'Rank', '']:
                print(f"\n✅ Found player: {potential_name}")
                current_player = {'name': potential_name}
                found_headshot = False  # Reset flag
                continue
        

        team_line = row_data[1] if len(row_data) > 1 else ''
        
        if current_player and any(team in team_line for team in ['Spurs', 'Nuggets', 'Thunder', 'Lakers', 'Warriors', 'Celtics', 'Heat', 'Mavericks', 'Bucks', 'Suns', 'Kings', 'Knicks', 'Pelicans', 'Clippers', 'Timberwolves', 'Cavaliers', 'Pacers', 'Magic', 'Sixers', '76ers', 'Grizzlies', 'Hawks', 'Bulls', 'Rockets', 'Jazz', 'Nets', 'Hornets', 'Pistons', 'Raptors', 'Wizards', 'Trail Blazers', 'Blazers']):
            
       
            for team_name in ['Spurs', 'Nuggets', 'Thunder', 'Lakers', 'Warriors', 'Celtics', 'Heat', 'Mavericks', 'Bucks', 'Suns', 'Kings', 'Knicks', 'Pelicans', 'Clippers', 'Timberwolves', 'Cavaliers', 'Pacers', 'Magic', 'Sixers', '76ers', 'Grizzlies', 'Hawks', 'Bulls', 'Rockets', 'Jazz', 'Nets', 'Hornets', 'Pistons', 'Raptors', 'Wizards', 'Trail Blazers', 'Blazers']:
                if team_name in team_line:
                    current_player['team'] = team_name
                    
         
                    pos_match = re.search(r'([A-Z]{1,2})$', team_line)
                    current_player['position'] = pos_match.group(1) if pos_match else 'F'
                    break
            
            print(f"   Team: {current_player.get('team', 'UNK')}, Position: {current_player.get('position', 'F')}")
            continue
        
        if row_data[0] == 'year':
           
            continue
        
   
        if current_player and ('STATISTICS' in row_data[0] or 'PROJECTIONS' in row_data[0]):
            
            year_type = 'Last Season (2024-25)' if 'STATISTICS' in row_data[0] else 'Projection (2025-26)'
            
            stats = {
                'name': current_player.get('name', ''),
                'team': current_player.get('team', 'UNK'),
                'position': current_player.get('position', 'F'),
                'year_type': year_type,
                'gp': row_data[1] if len(row_data) > 1 else '',
                'min': row_data[2] if len(row_data) > 2 else '',
                'fg_pct': row_data[3] if len(row_data) > 3 else '',
                'ft_pct': row_data[4] if len(row_data) > 4 else '',
                'fg3m': row_data[5] if len(row_data) > 5 else '',
                'reb': row_data[6] if len(row_data) > 6 else '',
                'ast': row_data[7] if len(row_data) > 7 else '',
                'ato': row_data[8] if len(row_data) > 8 else '',
                'stl': row_data[9] if len(row_data) > 9 else '',
                'blk': row_data[10] if len(row_data) > 10 else '',
                'to': row_data[11] if len(row_data) > 11 else '',
                'pts': row_data[12] if len(row_data) > 12 else '',
            }
            
            players_data.append(stats)
            print(f"   Added {year_type}: {stats['pts']} PTS, {stats['reb']} REB, {stats['ast']} AST")
            
            # If we just added projections, reset current_player
            if 'PROJECTIONS' in row_data[0]:
                current_player = None
    

    df = pd.DataFrame(players_data)
    

    column_order = ['name', 'team', 'position', 'year_type', 'gp', 'min', 'pts', 'reb', 'ast', 
                    'stl', 'blk', 'to', 'ato', 'fg3m', 'fg_pct', 'ft_pct']
    

    final_columns = [col for col in column_order if col in df.columns]
    df = df[final_columns]
    

    df.to_csv(output_file, index=False)
    
    print(f"\n✅ Reformatted successfully!")
    print(f"   Output: {output_file}")
    print(f"   Total rows: {len(df)} ({len(df)//2} players × 2 rows each)")
    print(f"\n📊 Preview:")
    print(df.head(10).to_string(index=False))
    
    return df

def main():

    print("🏀 ESPN Projections CSV Reformatter")
    print("=" * 60)
    
    try:
        df = reformat_espn_projections('../data/current/Book2.csv')
        
        print("\n" + "=" * 60)
        print("✅ COMPLETE!")
        print("=" * 60)
        print("\nFile format:")
        print("  • One header row")
        print("  • Two rows per player (Last Season + Projection)")
        print("  • Columns: name, team, position, year_type, gp, min, pts, reb, ast, ...")
        
    except FileNotFoundError:
        print("❌ Error: Book2.csv not found in current directory")
        print("💡 Make sure Book2.csv is in the same folder as this script")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
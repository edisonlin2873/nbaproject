import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
import pickle
import os
from datetime import datetime

class NBAGamePredictor:
    def __init__(self):
        self.model_classification = None
        self.model_regression = None
        self.feature_columns = None
        self.data_path = '../data'
        self.team_names = self.load_team_names()
        
    def load_team_names(self):
        """Load team ID to name mapping"""
        team_map = {
            1610612737: 'ATL', 1610612738: 'BOS', 1610612751: 'BKN', 1610612766: 'CHA',
            1610612741: 'CHI', 1610612739: 'CLE', 1610612742: 'DAL', 1610612743: 'DEN',
            1610612765: 'DET', 1610612744: 'GSW', 1610612745: 'HOU', 1610612754: 'IND',
            1610612746: 'LAC', 1610612747: 'LAL', 1610612763: 'MEM', 1610612748: 'MIA',
            1610612749: 'MIL', 1610612750: 'MIN', 1610612740: 'NOP', 1610612752: 'NYK',
            1610612760: 'OKC', 1610612753: 'ORL', 1610612755: 'PHI', 1610612756: 'PHX',
            1610612757: 'POR', 1610612758: 'SAC', 1610612759: 'SAS', 1610612761: 'TOR',
            1610612762: 'UTA', 1610612764: 'WAS'
        }
        return team_map
    
    def get_team_name(self, team_id):
        """Convert team ID to abbreviation"""
        try:
            return self.team_names.get(int(team_id), f'Team_{team_id}')
        except:
            return str(team_id)
        
    def load_training_data(self, file_path='../data/processed/training_features.csv'):
        """Load the feature-engineered data"""
        print("Loading training data...")
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Training features not found at {file_path}")
        
        df = pd.read_csv(file_path)
        print(f"Loaded {len(df)} games")
        print(f"Columns: {df.shape[1]}")
        
        return df
    
    def prepare_features_and_targets(self, df):
        """Separate features from target variables"""
        print("\nPreparing features and targets...")
        
        exclude_cols = ['game_id', 'game_date', 'home_team_id', 'away_team_id', 
                       'home_score', 'away_score', 'home_win', 'point_differential']
        
        self.feature_columns = [col for col in df.columns if col not in exclude_cols]
        
        X = df[self.feature_columns]
        y_classification = df['home_win']
        y_regression = df['point_differential']
        
        print(f"Features: {len(self.feature_columns)}")
        print(f"Training samples: {len(X)}")
        print(f"Home win rate: {y_classification.mean():.2%}")
        
        return X, y_classification, y_regression
    
    def split_data_by_time(self, df, test_size=0.2):
        """Split data chronologically (important for time series!)"""
        print("\nSplitting data by time...")
        
        if 'game_date' in df.columns:
            df['game_date'] = pd.to_datetime(df['game_date'], errors='coerce')
        
        df = df.sort_values('game_date')
        
        split_idx = int(len(df) * (1 - test_size))
        
        train_df = df.iloc[:split_idx]
        test_df = df.iloc[split_idx:]
        
        train_max = train_df['game_date'].max()
        test_min = test_df['game_date'].min()
        train_date_str = train_max.date() if pd.notna(train_max) else 'N/A'
        test_date_str = test_min.date() if pd.notna(test_min) else 'N/A'
        
        print(f"Training set: {len(train_df)} games (through {train_date_str})")
        print(f"Test set: {len(test_df)} games (from {test_date_str})")
        
        return train_df, test_df
    
    def train_classification_model(self, X_train, y_train, X_test, y_test):
        """Train XGBoost for win/loss prediction"""
        print("\nTraining Classification Model (Win/Loss)...")
        
        params = {
            'objective': 'binary:logistic',
            'eval_metric': 'logloss',
            'max_depth': 6,
            'learning_rate': 0.1,
            'n_estimators': 300,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'random_state': 42,
            'early_stopping_rounds': 20,
            'verbosity': 0
        }
        
        self.model_classification = xgb.XGBClassifier(**params)
        
        self.model_classification.fit(
            X_train, y_train,
            eval_set=[(X_train, y_train), (X_test, y_test)],
            verbose=False
        )
        
        y_pred = self.model_classification.predict(X_test)
        y_pred_proba = self.model_classification.predict_proba(X_test)[:, 1]
        
        accuracy = accuracy_score(y_test, y_pred)
        logloss = log_loss(y_test, y_pred_proba)
        roc_auc = roc_auc_score(y_test, y_pred_proba)
        
        print("\nClassification Results:")
        print(f"Accuracy: {accuracy:.3f}")
        print(f"Log Loss: {logloss:.3f}")
        print(f"ROC-AUC: {roc_auc:.3f}")
        
        cm = confusion_matrix(y_test, y_pred)
        print("\nConfusion Matrix:")
        print(f"True Neg: {cm[0,0]:4d}  |  False Pos: {cm[0,1]:4d}")
        print(f"False Neg: {cm[1,0]:4d}  |  True Pos: {cm[1,1]:4d}")
        
        return self.model_classification
    
    def train_regression_model(self, X_train, y_train, X_test, y_test):
        """Train XGBoost for point differential prediction"""
        print("\nTraining Regression Model (Point Differential)...")
        
        params = {
            'objective': 'reg:squarederror',
            'eval_metric': 'rmse',
            'max_depth': 6,
            'learning_rate': 0.1,
            'n_estimators': 300,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'random_state': 42,
            'early_stopping_rounds': 20,
            'verbosity': 0
        }
        
        self.model_regression = xgb.XGBRegressor(**params)
        
        self.model_regression.fit(
            X_train, y_train,
            eval_set=[(X_train, y_train), (X_test, y_test)],
            verbose=False
        )
        
        y_pred = self.model_regression.predict(X_test)
        rmse = np.sqrt(np.mean((y_test - y_pred) ** 2))
        mae = np.mean(np.abs(y_test - y_pred))
        
        print("\nRegression Results:")
        print(f"RMSE: {rmse:.2f} points")
        print(f"MAE: {mae:.2f} points")
        
        return self.model_regression
    
    def plot_feature_importance(self, top_n=20):
        """Plot most important features"""
        print("\nPlotting feature importance...")
        
        if self.model_classification is None:
            print("No model trained yet")
            return
        
        importance = self.model_classification.feature_importances_
        feature_importance = pd.DataFrame({
            'feature': self.feature_columns,
            'importance': importance
        }).sort_values('importance', ascending=False).head(top_n)
        
        plt.figure(figsize=(10, 8))
        plt.barh(range(top_n), feature_importance['importance'].values)
        plt.yticks(range(top_n), feature_importance['feature'].values)
        plt.xlabel('Importance')
        plt.title(f'Top {top_n} Most Important Features')
        plt.tight_layout()
        
        output_path = '../data/processed/feature_importance.png'
        plt.savefig(output_path)
        print(f"Saved to {output_path}")
        plt.close()
        
        return feature_importance
    
    def save_models(self):
        """Save trained models"""
        print("\nSaving models...")
        
        models_dir = '../data/models'
        os.makedirs(models_dir, exist_ok=True)
        
        if self.model_classification:
            class_path = f'{models_dir}/xgboost_classification.pkl'
            with open(class_path, 'wb') as f:
                pickle.dump(self.model_classification, f)
            print(f"Classification model saved to {class_path}")
        
        if self.model_regression:
            reg_path = f'{models_dir}/xgboost_regression.pkl'
            with open(reg_path, 'wb') as f:
                pickle.dump(self.model_regression, f)
            print(f"Regression model saved to {reg_path}")
        
        feature_path = f'{models_dir}/feature_columns.pkl'
        with open(feature_path, 'wb') as f:
            pickle.dump(self.feature_columns, f)
        print(f"Feature columns saved to {feature_path}")
    
    def load_models(self):
        """Load trained models"""
        print("\nLoading models...")
        
        models_dir = '../data/models'
        
        class_path = f'{models_dir}/xgboost_classification.pkl'
        if os.path.exists(class_path):
            with open(class_path, 'rb') as f:
                self.model_classification = pickle.load(f)
            print("Classification model loaded")
        
        reg_path = f'{models_dir}/xgboost_regression.pkl'
        if os.path.exists(reg_path):
            with open(reg_path, 'rb') as f:
                self.model_regression = pickle.load(f)
            print("Regression model loaded")
        
        feature_path = f'{models_dir}/feature_columns.pkl'
        if os.path.exists(feature_path):
            with open(feature_path, 'rb') as f:
                self.feature_columns = pickle.load(f)
            print("Feature columns loaded")
    
    def predict_game(self, home_features, away_features, diff_features):
        """
        Predict outcome for a single game
        
        Args:
            home_features: dict of home team features
            away_features: dict of away team features
            diff_features: dict of differential features
        
        Returns:
            dict with predictions
        """
        if self.model_classification is None:
            raise ValueError("Models not trained or loaded yet!")
        
        all_features = {**home_features, **away_features, **diff_features}
        
        features_df = pd.DataFrame([all_features])[self.feature_columns]
        
        win_prob = self.model_classification.predict_proba(features_df)[0, 1]
        point_diff = self.model_regression.predict(features_df)[0]
        
        confidence = max(win_prob, 1 - win_prob)
        
        return {
            'home_win_probability': round(win_prob * 100, 1),
            'away_win_probability': round((1 - win_prob) * 100, 1),
            'predicted_winner': 'home' if win_prob > 0.5 else 'away',
            'confidence': round(confidence * 100, 1),
            'predicted_point_differential': round(point_diff, 1),
            'predicted_spread': f"Home {point_diff:+.1f}"
        }
    
    def predict_todays_games(self, todays_features_df):
        """
        Predict all games from a prepared features DataFrame
        
        Args:
            todays_features_df: DataFrame with same structure as training data
        
        Returns:
            DataFrame with predictions
        """
        print("\nMaking predictions...")
        
        if self.model_classification is None:
            raise ValueError("Models not trained or loaded yet!")
        
        print("\nDIAGNOSTIC CHECK:")
        print(f"Expected features: {len(self.feature_columns)}")
        print(f"Provided features: {len(todays_features_df.columns)}")
        
        missing_features = set(self.feature_columns) - set(todays_features_df.columns)
        extra_features = set(todays_features_df.columns) - set(self.feature_columns)
        
        if missing_features:
            print(f"MISSING FEATURES: {list(missing_features)[:5]}")
        if extra_features:
            print(f"Extra columns (will be ignored): {list(extra_features)[:5]}")
        
        X = todays_features_df[self.feature_columns]
        
        print(f"\nFeature value ranges:")
        for col in ['home_PTS_L5', 'away_PTS_L5', 'diff_PTS_L5']:
            if col in X.columns:
                print(f"  {col}: {X[col].min():.1f} to {X[col].max():.1f}")
        
        if X.isnull().any().any():
            print("WARNING: NaN values found in features!")
            print(f"Columns with NaN: {X.columns[X.isnull().any()].tolist()}")
        
        if np.isinf(X.values).any():
            print("WARNING: Infinite values found in features!")
        
        win_probs = self.model_classification.predict_proba(X)[:, 1]
        point_diffs = self.model_regression.predict(X)
        
        if (win_probs > 0.99).any() or (win_probs < 0.01).any():
            print("\nWARNING: Extreme probability detected!")
            print("This suggests possible data leakage or feature mismatch")
            print(f"Min prob: {win_probs.min():.4f}, Max prob: {win_probs.max():.4f}")
        
        results = todays_features_df[['game_id', 'game_date', 'home_team_id', 'away_team_id']].copy()
        
        results['home_team'] = results['home_team_id'].apply(self.get_team_name)
        results['away_team'] = results['away_team_id'].apply(self.get_team_name)
        
        results['home_win_probability'] = (win_probs * 100).round(1)
        results['away_win_probability'] = ((1 - win_probs) * 100).round(1)
        results['predicted_winner'] = results.apply(
            lambda row: row['home_team'] if win_probs[row.name] > 0.5 else row['away_team'], 
            axis=1
        )
        results['confidence'] = [max(p, 1-p) * 100 for p in win_probs]
        results['predicted_point_differential'] = point_diffs.round(1)
        
        print(f"Generated predictions for {len(results)} games")
        
        return results
    
    def train_full_pipeline(self):
        """Complete training pipeline"""
        print("=" * 60)
        print("NBA XGBOOST TRAINING PIPELINE")
        print("=" * 60)
        
        df = self.load_training_data()
        
        train_df, test_df = self.split_data_by_time(df, test_size=0.2)
        
        X_train, y_class_train, y_reg_train = self.prepare_features_and_targets(train_df)
        X_test, y_class_test, y_reg_test = self.prepare_features_and_targets(test_df)
        
        self.train_classification_model(X_train, y_class_train, X_test, y_class_test)
        
        self.train_regression_model(X_train, y_reg_train, X_test, y_reg_test)
        
        self.plot_feature_importance(top_n=20)
        
        self.save_models()
        
        print("\nTRAINING COMPLETE!")
        
        return self.model_classification, self.model_regression

def main():
    """Main execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Train or predict with XGBoost')
    parser.add_argument('--mode', choices=['train', 'predict'], required=True,
                       help='Mode: train new models or predict with existing')
    parser.add_argument('--predict-file', type=str,
                       help='CSV file with features for prediction')
    
    args = parser.parse_args()
    
    predictor = NBAGamePredictor()
    
    if args.mode == 'train':
        predictor.train_full_pipeline()
        
    elif args.mode == 'predict':
        predictor.load_models()
        
        if args.predict_file:
            predict_df = pd.read_csv(args.predict_file)
            predictions = predictor.predict_todays_games(predict_df)
            
            output_path = '../data/predictions/predictions_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '.csv'
            os.makedirs('../data/predictions', exist_ok=True)
            predictions.to_csv(output_path, index=False)
            
            print(f"Predictions saved to {output_path}")
            print("\nSample predictions:")
            print(predictions.head(10))
        else:
            print("Please provide --predict-file for prediction mode")

if __name__ == "__main__":
    main()
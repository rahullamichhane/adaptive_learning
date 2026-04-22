"""
ML Content Trainer Module
Trains AI/ML models from existing quizzes, games, and student performance data.
"""

import os
import json
import pickle
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from django.conf import settings

# ML Libraries
try:
    from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, classification_report
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    print("Warning: scikit-learn not available. Using fallback mode.")


class ContentTrainer:
    """
    Trains ML models from existing content (quizzes, games) and student performance.
    Learns patterns to generate better questions.
    """
    
    def __init__(self, model_dir: Optional[str] = None):
        self.model_dir = model_dir or os.path.join(settings.BASE_DIR, 'ml_models', 'trained')
        os.makedirs(self.model_dir, exist_ok=True)
        
        # Encoders and scalers
        self.subject_encoder = LabelEncoder()
        self.chapter_encoder = LabelEncoder()
        self.topic_encoder = LabelEncoder()
        self.difficulty_encoder = LabelEncoder()
        self.question_type_encoder = LabelEncoder()
        self.scaler = StandardScaler()
        
        # Trained models
        self.difficulty_model = None
        self.question_type_model = None
        self.performance_model = None
        self.question_quality_model = None
        
        # Training data
        self.feature_names = [
            'subject_encoded', 'chapter_encoded', 'topic_encoded',
            'class_level', 'difficulty', 'question_count', 'avg_score',
            'completion_rate', 'time_taken'
        ]
        
        self._load_models()
    
    def _load_models(self):
        """Load pre-trained models if available"""
        try:
            # Load encoders
            encoders_path = os.path.join(self.model_dir, 'encoders.pkl')
            if os.path.exists(encoders_path):
                with open(encoders_path, 'rb') as f:
                    encoders = pickle.load(f)
                    self.subject_encoder = encoders.get('subject', LabelEncoder())
                    self.chapter_encoder = encoders.get('chapter', LabelEncoder())
                    self.topic_encoder = encoders.get('topic', LabelEncoder())
                    self.difficulty_encoder = encoders.get('difficulty', LabelEncoder())
                    self.question_type_encoder = encoders.get('question_type', LabelEncoder())
            
            # Load models
            model_files = {
                'difficulty_model.pkl': 'difficulty_model',
                'question_type_model.pkl': 'question_type_model',
                'performance_model.pkl': 'performance_model',
            }
            
            for filename, attr in model_files.items():
                path = os.path.join(self.model_dir, filename)
                if os.path.exists(path):
                    with open(path, 'rb') as f:
                        setattr(self, attr, pickle.load(f))
                        
        except Exception as e:
            print(f"Warning: Could not load models: {e}")
    
    def _save_models(self):
        """Save trained models to disk"""
        try:
            # Save encoders
            encoders = {
                'subject': self.subject_encoder,
                'chapter': self.chapter_encoder,
                'topic': self.topic_encoder,
                'difficulty': self.difficulty_encoder,
                'question_type': self.question_type_encoder,
            }
            with open(os.path.join(self.model_dir, 'encoders.pkl'), 'wb') as f:
                pickle.dump(encoders, f)
            
            # Save models
            if self.difficulty_model:
                with open(os.path.join(self.model_dir, 'difficulty_model.pkl'), 'wb') as f:
                    pickle.dump(self.difficulty_model, f)
            if self.question_type_model:
                with open(os.path.join(self.model_dir, 'question_type_model.pkl'), 'wb') as f:
                    pickle.dump(self.question_type_model, f)
            if self.performance_model:
                with open(os.path.join(self.model_dir, 'performance_model.pkl'), 'wb') as f:
                    pickle.dump(self.performance_model, f)
                    
        except Exception as e:
            print(f"Error saving models: {e}")
    
    def extract_features_from_quizzes(self, quizzes) -> Tuple[np.ndarray, np.ndarray]:
        """
        Extract features from existing quizzes for training.
        
        Args:
            quizzes: QuerySet of Quiz objects
            
        Returns:
            X: Feature matrix, y: Difficulty labels
        """
        features = []
        labels = []
        
        for quiz in quizzes:
            # Get quiz statistics
            attempts = quiz.attempts.all()
            if not attempts:
                continue
            
            avg_score = np.mean([a.percentage for a in attempts])
            completion_rate = len(attempts) / max(1, quiz.questions.count())
            avg_time = np.mean([(a.completed_at - a.started_at).seconds / 60 
                              for a in attempts if a.completed_at])
            
            feature = [
                self._encode_subject(quiz.subject_obj.name if quiz.subject_obj else quiz.subject),
                self._encode_chapter(quiz.chapter.name if quiz.chapter else ''),
                0,  # topic (not always available)
                int(quiz.class_level.replace('Grade ', '').replace('Class ', '')) if quiz.class_level else 5,
                quiz.difficulty_level,
                quiz.questions.count(),
                avg_score,
                completion_rate,
                avg_time
            ]
            features.append(feature)
            labels.append(quiz.difficulty_level)
        
        return np.array(features), np.array(labels)
    
    def extract_features_from_questions(self, questions) -> Tuple[np.ndarray, np.ndarray]:
        """
        Extract features from questions for question type prediction.
        """
        features = []
        labels = []
        
        for question in questions:
            quiz = question.quiz
            
            # Text-based features (simplified)
            text_length = len(question.text)
            has_options = len(question.options) > 0 if question.options else False
            
            feature = [
                self._encode_subject(quiz.subject_obj.name if quiz.subject_obj else quiz.subject),
                self._encode_chapter(quiz.chapter.name if quiz.chapter else ''),
                text_length,
                1 if has_options else 0,
                quiz.difficulty_level,
            ]
            features.append(feature)
            labels.append(question.question_type)
        
        return np.array(features), np.array(labels)
    
    def _encode_subject(self, subject: str) -> int:
        """Encode subject string to integer"""
        try:
            return self.subject_encoder.transform([subject])[0]
        except:
            return 0
    
    def _encode_chapter(self, chapter: str) -> int:
        """Encode chapter string to integer"""
        try:
            return self.chapter_encoder.transform([chapter])[0]
        except:
            return 0
    
    def train_difficulty_model(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
        """
        Train model to predict appropriate difficulty based on content features.
        
        Args:
            X: Feature matrix
            y: Difficulty labels (1, 2, 3)
            
        Returns:
            Training results
        """
        if not ML_AVAILABLE:
            return {'success': False, 'error': 'ML libraries not available'}
        
        if len(X) < 10:
            return {'success': False, 'error': 'Not enough data for training (need at least 10 samples)'}
        
        try:
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Train model
            self.difficulty_model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42
            )
            self.difficulty_model.fit(X_train_scaled, y_train)
            
            # Evaluate
            y_pred = self.difficulty_model.predict(X_test_scaled)
            accuracy = accuracy_score(y_test, y_pred)
            
            # Save model
            self._save_models()
            
            return {
                'success': True,
                'accuracy': accuracy,
                'samples_trained': len(X),
                'model_type': 'RandomForestClassifier'
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def train_question_type_model(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
        """Train model to predict question type based on content."""
        if not ML_AVAILABLE:
            return {'success': False, 'error': 'ML libraries not available'}
        
        if len(X) < 10:
            return {'success': False, 'error': 'Not enough data for training'}
        
        try:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            self.question_type_model = RandomForestClassifier(
                n_estimators=100,
                random_state=42
            )
            self.question_type_model.fit(X_train, y_train)
            
            y_pred = self.question_type_model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            
            self._save_models()
            
            return {
                'success': True,
                'accuracy': accuracy,
                'samples_trained': len(X)
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def predict_difficulty(self, subject: str, chapter: str, class_level: int, 
                         question_count: int, avg_score: float = 50) -> int:
        """
        Predict appropriate difficulty for new content.
        
        Args:
            subject: Subject name
            chapter: Chapter name
            class_level: Class/grade level
            question_count: Number of questions
            avg_score: Average student score (optional)
            
        Returns:
            Predicted difficulty (1, 2, or 3)
        """
        if self.difficulty_model is None:
            return 2  # Default to medium
        
        try:
            # Encode features
            subject_enc = self._encode_subject(subject)
            chapter_enc = self._encode_chapter(chapter)
            
            features = np.array([[
                subject_enc, chapter_enc, 0, class_level,
                2, question_count, avg_score, 0.8, 20
            ]])
            
            features_scaled = self.scaler.transform(features)
            prediction = self.difficulty_model.predict(features_scaled)
            
            return int(prediction[0])
            
        except Exception as e:
            print(f"Prediction error: {e}")
            return 2
    
    def get_training_stats(self) -> Dict[str, Any]:
        """Get statistics about trained models and data."""
        stats = {
            'models_loaded': {
                'difficulty_model': self.difficulty_model is not None,
                'question_type_model': self.question_type_model is not None,
                'performance_model': self.performance_model is not None,
            },
            'model_dir': self.model_dir,
            'ml_available': ML_AVAILABLE,
        }
        
        # Check for existing data files
        data_info_path = os.path.join(self.model_dir, 'training_info.json')
        if os.path.exists(data_info_path):
            with open(data_info_path, 'r') as f:
                stats['training_info'] = json.load(f)
        
        return stats


def train_from_database(teacher_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Main function to train models from existing database content.
    
    Args:
        teacher_id: Optional teacher ID to filter content
        
    Returns:
        Training results
    """
    if not ML_AVAILABLE:
        return {'success': False, 'error': 'ML libraries not available'}
    
    try:
        import django
        django.setup()
        
        from apps.learning.models import Quiz, Question
        from apps.games.models import Game
        
        trainer = ContentTrainer()
        
        results = {
            'difficulty_model': {'success': False},
            'question_type_model': {'success': False},
            'total_quizzes': 0,
            'total_questions': 0,
            'total_games': 0,
        }
        
        # Get quizzes
        if teacher_id:
            quizzes = Quiz.objects.filter(created_by_id=teacher_id)
            games = Game.objects.filter(created_by_id=teacher_id)
        else:
            quizzes = Quiz.objects.all()
            games = Game.objects.all()
        
        results['total_quizzes'] = quizzes.count()
        results['total_games'] = games.count()
        
        # Train difficulty model from quizzes
        if quizzes.exists():
            X, y = trainer.extract_features_from_quizzes(quizzes)
            if len(X) > 0:
                results['difficulty_model'] = trainer.train_difficulty_model(X, y)
        
        # Train question type model from questions
        questions = Question.objects.filter(quiz__in=quizzes)
        results['total_questions'] = questions.count()
        
        if questions.exists():
            X, y = trainer.extract_features_from_questions(questions)
            if len(X) > 0:
                results['question_type_model'] = trainer.train_question_type_model(X, y)
        
        # Save training info
        training_info = {
            'last_trained': datetime.now().isoformat(),
            'total_quizzes': results['total_quizzes'],
            'total_questions': results['total_questions'],
            'total_games': results['total_games'],
            'teacher_id': teacher_id,
        }
        
        with open(os.path.join(trainer.model_dir, 'training_info.json'), 'w') as f:
            json.dump(training_info, f)
        
        results['success'] = True
        return results
        
    except Exception as e:
        return {'success': False, 'error': str(e)}


def get_recommended_difficulty(subject: str, chapter: str, class_level: int,
                               question_count: int = 5) -> int:
    """
    Get AI-recommended difficulty for new content.
    
    Usage:
        difficulty = get_recommended_difficulty(
            subject="Mathematics",
            chapter="Addition",
            class_level=1,
            question_count=5
        )
    """
    trainer = ContentTrainer()
    return trainer.predict_difficulty(subject, chapter, class_level, question_count)
"""
AI/ML Question Generator Module
Generates quiz questions and game content using AI and templates.
Supports multiple AI providers: OpenAI, Anthropic (Claude), Google (Gemini)
"""

import os
import json
import random
from typing import List, Dict, Any, Optional

# Try to import AI clients
OPENAI_AVAILABLE = False
ANTHROPIC_AVAILABLE = False
GEMINI_AVAILABLE = False

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    pass

try:
    from anthropic import Anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    pass

try:
    import google.generativeai as google_genai
    GEMINI_AVAILABLE = True
except ImportError:
    pass


# Question type definitions with hints support
QUESTION_TYPES = {
    'multiple_choice': {
        'name': 'Multiple Choice',
        'options': 4,
        'has_hints': True,
        'has_explanation': True,
        'template': 'Choose the correct answer from the options below.'
    },
    'true_false': {
        'name': 'True/False',
        'options': 2,
        'has_hints': True,
        'has_explanation': True,
        'template': 'Determine whether the statement is true or false.'
    },
    'short_answer': {
        'name': 'Short Answer',
        'options': 0,
        'has_hints': True,
        'has_explanation': True,
        'template': 'Provide a brief answer to the question.'
    },
    'fill_blank': {
        'name': 'Fill in the Blank',
        'options': 0,
        'has_hints': True,
        'has_explanation': True,
        'template': 'Fill in the missing word(s) to complete the sentence.'
    },
    'matching': {
        'name': 'Matching',
        'options': 0,
        'has_hints': False,
        'has_explanation': True,
        'template': 'Match the items in Column A with their corresponding items in Column B.'
    },
    'ordering': {
        'name': 'Ordering/Sequencing',
        'options': 0,
        'has_hints': False,
        'has_explanation': True,
        'template': 'Arrange the following items in the correct order.'
    },
    'essay': {
        'name': 'Essay',
        'options': 0,
        'has_hints': True,
        'has_explanation': False,
        'template': 'Write a detailed essay answering the following question.'
    },
    'numerical': {
        'name': 'Numerical Answer',
        'options': 0,
        'has_hints': True,
        'has_explanation': True,
        'template': 'Provide a numerical answer to the question.'
    },
}


class QuestionGenerator:
    """AI-powered question generator for quizzes and games"""
    
    def __init__(self, api_key: Optional[str] = None, provider: str = 'auto'):
        """
        Initialize the question generator.
        
        Args:
            api_key: API key for the AI provider (auto-detected from env if not provided)
            provider: AI provider to use ('auto', 'openai', 'anthropic', 'gemini', 'template')
        """
        self.api_key = api_key or os.environ.get('OPENAI_API_KEY') or os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('GEMINI_API_KEY')
        self.provider = provider
        self.client = None
        
        # Auto-detect best available provider
        if provider == 'auto':
            provider = self._detect_best_provider()
        
        self.provider = provider
        self._init_client()
    
    def _detect_best_provider(self) -> str:
        """Detect the best available AI provider"""
        # Check for API keys in order of preference
        if os.environ.get('ANTHROPIC_API_KEY') and ANTHROPIC_AVAILABLE:
            return 'anthropic'
        elif os.environ.get('GEMINI_API_KEY') and GEMINI_AVAILABLE:
            return 'gemini'
        elif os.environ.get('OPENAI_API_KEY') and OPENAI_AVAILABLE:
            return 'openai'
        return 'template'
    
    def _init_client(self):
        """Initialize the AI client based on provider"""
        if self.provider == 'openai' and OPENAI_AVAILABLE and self.api_key:
            self.client = OpenAI(api_key=self.api_key)
        elif self.provider == 'anthropic' and ANTHROPIC_AVAILABLE:
            # Anthropic uses different env var
            self.api_key = self.api_key or os.environ.get('ANTHROPIC_API_KEY')
            if self.api_key:
                self.client = Anthropic(api_key=self.api_key)
        elif self.provider == 'gemini' and GEMINI_AVAILABLE:
            self.api_key = self.api_key or os.environ.get('GEMINI_API_KEY')
            if self.api_key:
                google_genai.configure(api_key=self.api_key)
                self.client = google_genai
    


    def _generate_with_llm(self, subject, chapter, topic, grade, 
                           difficulty, question_count, question_type,
                           include_hints, include_explanations):
        """Generate questions using LLM API (OpenAI, Anthropic, or Gemini)"""
        import json
        
        type_instructions = {
            'multiple_choice': 'Generate multiple choice questions with 4 options.',
            'true_false': 'Generate true/false questions.',
            'short_answer': 'Generate short answer questions.',
            'fill_blank': 'Generate fill-in-the-blank questions.',
        }
        
        diff_text = {1: 'easy', 2: 'medium', 3: 'hard'}.get(difficulty, 'medium')
        qtype = type_instructions.get(question_type, 'multiple choice')
        
        prompt = "Generate " + str(question_count) + " " + question_type + " questions for " + grade + " grade " + subject
        prompt += " (Chapter: " + chapter + ", Topic: " + topic + "). Difficulty: " + diff_text + ". " + qtype
        prompt += "\nFor each question provide: question_text, options (for MCQ), correct_answer, hint, explanation. Return as JSON array."
        
        if self.provider == 'openai' and self.client:
            return self._call_openai(prompt, question_type, difficulty)
        elif self.provider == 'anthropic' and self.client:
            return self._call_anthropic(prompt, question_type, difficulty)
        elif self.provider == 'gemini' and self.client:
            return self._call_gemini(prompt, question_type, difficulty)
        
        return self._generate_with_templates(subject, chapter, topic, grade, difficulty, question_count, question_type, include_hints, include_explanations)
    
    def _call_openai(self, prompt, question_type, difficulty):
        """Call OpenAI API"""
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )
            text = response.choices[0].message.content
            import re
            json_match = re.search(r'\[.*\]', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except Exception as e:
            print("OpenAI error: " + str(e))
        return []
    
    def _call_anthropic(self, prompt, question_type, difficulty):
        """Call Anthropic Claude API"""
        try:
            response = self.client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}]
            )
            text = response.content[0].text
            import re
            json_match = re.search(r'\[.*\]', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except Exception as e:
            print("Anthropic error: " + str(e))
        return []
    
    def _call_gemini(self, prompt, question_type, difficulty):
        """Call Google Gemini API"""
        try:
            response = self.client.models.generate_content(
                model="gemini-pro",
                contents=prompt
            )
            text = response.text
            import re
            json_match = re.search(r'\[.*\]', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except Exception as e:
            print("Gemini error: " + str(e))
        return []


    def generate_quiz_questions(
        self,
        subject: str,
        chapter: str,
        topic: str,
        grade: str,
        difficulty: int = 1,
        question_count: int = 5,
        question_type: str = 'multiple_choice',
        include_hints: bool = True,
        include_explanations: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Generate quiz questions using AI or templates.
        
        Args:
            subject: Subject name (e.g., Mathematics, Science)
            chapter: Chapter name
            topic: Topic name
            grade: Grade/class level
            difficulty: 1 (Easy), 2 (Medium), 3 (Hard)
            question_count: Number of questions to generate
            question_type: Type of questions (multiple_choice, true_false, short_answer, fill_blank, etc.)
            include_hints: Whether to include hints for each question
            include_explanations: Whether to include explanations
        
        Returns:
            List of question dictionaries with question_text, options, correct_answer, 
            explanation, hint, question_type, points
        """
        # Try LLM generation first (OpenAI, Anthropic, Gemini)
        if self.client and self.provider != 'template':
            try:
                return self._generate_with_llm(
                    subject, chapter, topic, grade, 
                    difficulty, question_count, question_type,
                    include_hints, include_explanations
                )
            except Exception as e:
                print(f"LLM generation failed ({self.provider}): {e}. Falling back to template.")
        
        # Fall back to template-based generation
        return self._generate_with_templates(
            subject, chapter, topic, grade,
            difficulty, question_count, question_type,
            include_hints, include_explanations
        )
    
    def _generate_with_ai(
        self,
        subject: str,
        chapter: str,
        topic: str,
        grade: str,
        difficulty: int,
        question_count: int,
        question_type: str,
        include_hints: bool = True,
        include_explanations: bool = True
    ) -> List[Dict[str, Any]]:
        """Generate questions using AI API (OpenAI, Anthropic, or Gemini)"""
        
        difficulty_text = {1: "easy", 2: "medium", 3: "hard"}[difficulty]
        
        # Build prompt based on question type
        prompt = self._build_ai_prompt(
            subject, chapter, topic, grade, difficulty_text,
            question_count, question_type, include_hints, include_explanations
        )
        
        if self.provider == 'openai':
            return self._generate_with_openai(prompt, question_type, difficulty, question_count)
        elif self.provider == 'anthropic':
            return self._generate_with_anthropic(prompt, question_type, difficulty, question_count)
        elif self.provider == 'gemini':
            return self._generate_with_gemini(prompt, question_type, difficulty, question_count)
        
        raise ValueError(f"Unsupported provider: {self.provider}")
    
    def _build_ai_prompt(
        self, subject: str, chapter: str, topic: str, grade: str,
        difficulty: str, question_count: int, question_type: str,
        include_hints: bool, include_explanations: bool
    ) -> str:
        """Build detailed prompt for AI"""
        
        # Question type specific instructions
        type_instructions = {
            'multiple_choice': 'Each question should have 4 options (A, B, C, D) with one correct answer.',
            'true_false': 'Each statement should be clearly true or false.',
            'short_answer': 'Questions should have concise factual answers (1-2 sentences or a number).',
            'fill_blank': 'Include a blank marker [BLANK] in the question for the missing word(s).',
            'matching': 'Create 2 columns of items to match. Include 4-6 pairs.',
            'ordering': 'List 4-6 items that need to be ordered sequentially.',
            'essay': 'Questions should require detailed written responses.',
            'numerical': 'Answers should be numbers with appropriate units.'
        }
        
        extra_fields = []
        if include_hints:
            extra_fields.append('"hint": "A brief hint to help the student"')
        if include_explanations:
            extra_fields.append('"explanation": "Explanation of why the answer is correct"')
        
        prompt = f"""Generate {question_count} {question_type} questions for a {grade} grade student.
Subject: {subject}
Chapter: {chapter}
Topic: {topic}
Difficulty: {difficulty}

{type_instructions.get(question_type, '')}

Return ONLY a JSON array with this exact structure:
[
  {{
    "question_text": "Question here?",
    "question_type": "{question_type}",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_answer": "Option A",
    {', '.join(extra_fields)}
  }}
]

Make sure:
- Questions are appropriate for {grade} grade students
- {difficulty} difficulty level
- Questions are educational and accurate
- Include only the JSON array, no other text.
- For matching: use format {{"column_a": [...], "column_b": [...]}}
- For ordering: use numbered list format ["1. first", "2. second", etc.]
- For numerical: include units in correct_answer
- All text in proper English"""
        
        return prompt
    
    def _generate_with_openai(
        self, prompt: str, question_type: str, difficulty: int, question_count: int
    ) -> List[Dict[str, Any]]:
        """Generate questions using OpenAI"""
        
        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=3000
        )
        
        return self._parse_ai_response(
            response.choices[0].message.content,
            question_type, difficulty
        )
    
    def _generate_with_anthropic(
        self, prompt: str, question_type: str, difficulty: int, question_count: int
    ) -> List[Dict[str, Any]]:
        """Generate questions using Anthropic Claude"""
        
        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=3000,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return self._parse_ai_response(
            response.content[0].text,
            question_type, difficulty
        )
    
    def _generate_with_gemini(
        self, prompt: str, question_type: str, difficulty: int, question_count: int
    ) -> List[Dict[str, Any]]:
        """Generate questions using Google Gemini"""
        
        model = self.client.GenerativeModel('gemini-1.5-pro')
        response = model.generate_content(prompt)
        
        return self._parse_ai_response(
            response.text,
            question_type, difficulty
        )
    
    def _parse_ai_response(
        self, content: str, question_type: str, difficulty: int
    ) -> List[Dict[str, Any]]:
        """Parse AI response JSON"""
        
        # Clean markdown code blocks
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        
        questions = json.loads(content.strip())
        
        # Add metadata to each question
        for q in questions:
            q['question_type'] = question_type
            q['points'] = difficulty
            
            # Ensure hints exist
            if 'hint' not in q:
                q['hint'] = ''
        
        return questions
    
    def _generate_with_templates(
        self,
        subject: str,
        chapter: str,
        topic: str,
        grade: str,
        difficulty: int,
        question_count: int,
        question_type: str = 'multiple_choice',
        include_hints: bool = True,
        include_explanations: bool = True
    ) -> List[Dict[str, Any]]:
        """Generate questions by analyzing chapter/topic description"""
        
        # Analyze the topic to extract key concepts
        description = topic or chapter or ""
        keywords = self._extract_keywords(description)
        concepts = self._identify_concepts(description, subject)
        
        questions = []
        for i in range(question_count):
            q_type = question_type if i % 3 == 0 else ['multiple_choice', 'true_false', 'short_answer'][i % 3]
            question = self._generate_content_question(
                keywords, concepts, q_type, difficulty, i + 1,
                include_hints, include_explanations, subject, grade
            )
            if question:
                questions.append(question)
        
        return questions if questions else self._get_fallback_questions(keywords, concepts, question_count, question_type, difficulty)
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract key terms and concepts from text"""
        if not text:
            return []
        
        text = text.lower()
        
        # Common stopwords to remove
        stopwords = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
                    'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
                    'should', 'may', 'might', 'must', 'shall', 'can', 'to', 'of', 'in',
                    'for', 'on', 'with', 'at', 'by', 'from', 'as', 'into', 'through',
                    'during', 'before', 'after', 'above', 'below', 'between', 'under',
                    'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where',
                    'why', 'how', 'all', 'each', 'few', 'more', 'most', 'other', 'some',
                    'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than',
                    'too', 'very', 'just', 'and', 'but', 'if', 'or', 'because', 'until',
                    'while', 'that', 'which', 'who', 'whom', 'this', 'these', 'those',
                    'it', 'its', 'they', 'them', 'their', 'what', 'about', 'also', 'get'}
        
        # Extract words with 3+ characters
        words = [w.strip('.,!?;:()[]{}') for w in text.split() if len(w) > 2]
        words = [w for w in words if w not in stopwords]
        
        # Find multi-word phrases
        phrases = []
        text_lower = text.lower()
        common_phrases = ['photosynthesis', 'cell division', 'newton law', 'water cycle',
                         'carbon cycle', 'nuclear fission', 'quadratic equation', 
                         'linear equation', 'chemical reaction', 'kinetic energy']
        for phrase in common_phrases:
            if phrase in text_lower:
                phrases.append(phrase)
        
        return list(set(words + phrases))[:20]
    
    def _identify_concepts(self, text: str, subject: str) -> Dict[str, List[str]]:
        """Identify subject-specific concepts from text"""
        text_lower = text.lower()
        subject_lower = (subject or "").lower()
        
        concepts = {
            'definitions': [], 'processes': [], 'formulas': [], 'laws': [], 
            'names': [], 'properties': [], 'examples': []
        }
        
        # Math concepts
        math_keywords = ['algebra', 'geometry', 'arithmetic', 'equation', 'formula',
                        'angle', 'triangle', 'circle', 'square', 'perimeter', 'area',
                        'volume', 'fraction', 'decimal', 'percentage', 'ratio', 'proportion']
        if any(k in text_lower or k in subject_lower for k in math_keywords):
            concepts['formulas'].extend(['Pythagorean theorem', 'quadratic formula', 'area formulas'])
            concepts['definitions'].extend(['variable', 'equation', 'function', 'expression'])
        
        # Science concepts
        science_keywords = ['science', 'physics', 'chemistry', 'biology', 'atom', 'cell',
                           'energy', 'force', 'motion', 'reaction', 'element', 'molecule']
        if any(k in text_lower or k in subject_lower for k in science_keywords):
            concepts['definitions'].extend(['atom', 'molecule', 'element', 'compound'])
            concepts['processes'].extend(['photosynthesis', 'respiration', 'digestion'])
            concepts['laws'].extend(['Newton\'s laws', 'laws of thermodynamics'])
        
        # Specific concept detection
        if 'photosynthesis' in text_lower:
            concepts['definitions'].append('Photosynthesis')
            concepts['processes'].append('conversion of sunlight to energy')
            concepts['formulas'].append('6CO2 + 6H2O + sunlight -> C6H12O6 + 6O2')
        if 'newton' in text_lower or 'force' in text_lower:
            concepts['laws'].append('F = ma')
            concepts['definitions'].append('force, mass, acceleration')
        if 'pythagorean' in text_lower or 'triangle' in text_lower:
            concepts['formulas'].append('a² + b² = c²')
            concepts['properties'].append('right triangle, hypotenuse')
        
        return concepts
    
    def _generate_content_question(self, keywords: List[str], concepts: Dict, 
                                     qtype: str, difficulty: int, qnum: int,
                                     include_hints: bool, include_explanations: bool,
                                     subject: str, grade: str) -> Dict:
        """Generate a question based on extracted concepts"""
        
        if not keywords and not concepts['definitions']:
            return self._get_fallback_questions(keywords, concepts, 1, qtype, difficulty)[0]
        
        # Build question from keywords
        main_concept = keywords[0] if keywords else (concepts['definitions'][0] if concepts['definitions'] else 'the topic')
        
        question_templates = {
            'multiple_choice': [
                f"What is {main_concept}?",
                f"Which of the following best describes {main_concept}?",
                f"Which statement about {main_concept} is TRUE?",
            ],
            'true_false': [
                f"{main_concept} is an important concept in {subject}.",
                f"The properties of {main_concept} include: ...",
            ],
            'short_answer': [
                f"Define {main_concept}.",
                f"Explain the significance of {main_concept}.",
                f"What is the relationship between {main_concept} and other concepts?",
            ],
            'fill_blank': [
                f"{main_concept} is _______ in nature.",
                f"The process of _______ involves {main_concept}.",
            ]
        }
        
        templates = question_templates.get(qtype, question_templates['multiple_choice'])
        question_text = templates[qnum % len(templates)]
        
        # Generate options based on difficulty
        if qtype == 'multiple_choice':
            options = self._generate_distractors(main_concept, concepts, difficulty)
            correct = self._get_correct_answer(main_concept, concepts)
            answer = correct
        else:
            options = []
            answer = self._get_correct_answer(main_concept, concepts)
        
        return {
            'question_text': question_text,
            'question_type': qtype,
            'options': options,
            'correct_answer': answer,
            'hint': f"Focus on the key characteristics of {main_concept}" if include_hints else '',
            'explanation': f"{main_concept} is an essential concept that helps understand {subject}" if include_explanations else '',
            'points': difficulty
        }
    
    def _generate_distractors(self, concept: str, concepts: Dict, difficulty: int) -> List[str]:
        """Generate wrong options (distractors) for MCQ"""
        # Common wrong answers based on concept type
        base_distractors = [
            f"Related to {concept}",
            f"Opposite of {concept}",
            f"Unrelated to {concept}",
            f"Partially correct about {concept}"
        ]
        
        # Add concept-based distractors
        if concepts['definitions']:
            for d in concepts['definitions'][:2]:
                if d != concept:
                    base_distractors.append(f"Similar to {d}")
        
        if concepts['formulas']:
            base_distractors.append(f"Formula: {concepts['formulas'][0]}")
        
        return base_distractors[:4]
    
    def _get_correct_answer(self, concept: str, concepts: Dict) -> str:
        """Get the correct answer for a concept"""
        if concepts['formulas']:
            return concepts['formulas'][0]
        if concepts['definitions']:
            return f"{concept} is a fundamental concept in the subject"
        return f"{concept} is an important element"
    
    def _get_fallback_questions(self, keywords: List[str], concepts: Dict,
                                  count: int, qtype: str, difficulty: int) -> List[Dict]:
        """Fallback questions when no specific content is found"""
        main_topic = keywords[0] if keywords else "this topic"
        
        questions = []
        for i in range(count):
            questions.append({
                'question_text': f"Explain the key concepts related to {main_topic}.",
                'question_type': qtype,
                'options': [] if qtype != 'multiple_choice' else [
                    f"Key aspect of {main_topic}",
                    f"Secondary feature of {main_topic}",
                    f"Unrelated concept",
                    f"Conflicting idea"
                ],
                'correct_answer': f"Understanding {main_topic} is essential",
                'hint': f"Review the chapter about {main_topic}" if difficulty < 3 else '',
                'explanation': f"This question tests your understanding of {main_topic}.",
                'points': difficulty
            })
        return questions
    
    def _get_templates(self, subject: str, chapter: str, topic: str, grade: str, difficulty: int, question_type: str = 'multiple_choice') -> List[Dict]:
        """Get question templates based on subject and topic"""
        
        subject_lower = subject.lower() if subject else ""
        chapter_lower = chapter.lower() if chapter else ""
        
        # Math templates - with multiple question types
        if "math" in subject_lower or "mathematics" in subject_lower or "arithmetic" in chapter_lower:
            templates = [
                # Multiple choice
                {"template": "What is {a} + {b}?", "type": "arithmetic", "params": {"a": (1, 50), "b": (1, 50)}, "operation": "add", "hint": "Add the two numbers together", "explanation": "Addition combines two numbers to get their sum"},
                {"template": "What is {a} - {b}?", "type": "arithmetic", "params": {"a": (10, 100), "b": (1, 50)}, "operation": "subtract", "hint": "Subtract the second number from the first", "explanation": "Subtraction finds the difference between two numbers"},
                {"template": "What is {a} × {b}?", "type": "arithmetic", "params": {"a": (2, 15), "b": (2, 15)}, "operation": "multiply", "hint": "Multiply the two numbers", "explanation": "Multiplication is repeated addition"},
                {"template": "What is {a} ÷ {b}?", "type": "arithmetic", "params": {"a": (2, 12), "b": (2, 12)}, "operation": "divide", "hint": "Divide the first number by the second", "explanation": "Division splits a number into equal parts"},
                {"template": "Solve: {a}x + {b} = {c}. What is x?", "type": "algebra", "params": {"a": (1, 5), "b": (1, 10), "c": (5, 25)}, "hint": "Isolate x by subtracting, then divide", "explanation": "Algebra: subtract b from c, then divide by a"},
                {"template": "What is {a}% of {b}?", "type": "percentage", "params": {"a": (10, 50), "b": (50, 200)}, "hint": "Multiply and divide by 100", "explanation": "Percentage = (a × b) / 100"},
                {"template": "Find the perimeter of a rectangle with length {a} and width {b}.", "type": "geometry", "params": {"a": (5, 30), "b": (3, 20)}, "hint": "Perimeter = 2 × (length + width)", "explanation": "Perimeter = 2(a + b) = 2a + 2b"},
                {"template": "What is the area of a rectangle with length {a} and width {b}?", "type": "geometry", "params": {"a": (5, 20), "b": (3, 15)}, "hint": "Area = length × width", "explanation": "Area = a × b"},
                {"template": "What is the square root of {a}?", "type": "sqrt", "params": {"a": (4, 225)}, "hint": "Find a number that multiplied by itself equals the given number", "explanation": "√a × √a = a"},
                {"template": "Find the average of {a}, {b}, and {c}.", "type": "average", "params": {"a": (1, 20), "b": (5, 30), "c": (10, 40)}, "hint": "Add all numbers and divide by 3", "explanation": "Average = (a + b + c) / 3"},
                {"template": "What is {a} + {b} + {c}?", "type": "triple_add", "params": {"a": (1, 20), "b": (1, 20), "c": (1, 20)}, "hint": "Add all three numbers in order", "explanation": "Sum of all three numbers"},
            ]
            
            # Add fill-in-the-blank, numerical templates
            if question_type in ['fill_blank', 'numerical']:
                templates.extend([
                    {"template": "{a} + {b} = ____", "type": "fill_blank", "params": {"a": (1, 30), "b": (1, 30)}, "operation": "add", "hint": "Add the two numbers", "explanation": "Sum = a + b"},
                    {"template": "{a} × {b} = ____", "type": "fill_blank", "params": {"a": (2, 12), "b": (2, 12)}, "operation": "multiply", "hint": "Multiply the numbers", "explanation": "Product = a × b"},
                ])
            
            return templates
        
        # Science templates
        elif "science" in subject_lower or "physics" in subject_lower or "chemistry" in subject_lower or "biology" in subject_lower:
            return [
                {"template": "What is the speed of light in vacuum?", "type": "fact", "answer": "299,792,458 m/s", "explanation": "Light travels at approximately 3×10⁸ m/s in vacuum"},
                {"template": "What is H2O commonly known as?", "type": "fact", "answer": "Water", "explanation": "H2O is the chemical formula for water"},
                {"template": "What is the chemical symbol for gold?", "type": "fact", "answer": "Au", "explanation": "Au comes from the Latin word 'aurum'"},
                {"template": "What planet is known as the Red Planet?", "type": "fact", "answer": "Mars", "explanation": "Mars appears red due to iron oxide on its surface"},
                {"template": "What is the powerhouse of the cell?", "type": "fact", "answer": "Mitochondria", "explanation": "Mitochondria produce ATP, the energy currency of cells"},
                {"template": "What is the atomic number of Carbon?", "type": "fact", "answer": "6", "explanation": "Carbon has 6 protons in its nucleus"},
                {"template": "What gas do plants absorb from the atmosphere?", "type": "fact", "answer": "Carbon dioxide (CO₂)", "explanation": "Plants use CO₂ in photosynthesis"},
            ]
        
        # English/Grammar templates
        elif "english" in subject_lower or "grammar" in subject_lower or "language" in subject_lower:
            return [
                {"template": "Choose the correct spelling: _____", "type": "spelling", 
                 "words": ["receive", "definite", "occurrence", "separate"], "hint": "Remember the common spelling rules", "explanation": "Use the standard English spelling"},
                {"template": "What is the plural of 'child'?", "type": "grammar", "nouns": ["child", "mouse", "foot", "tooth"], "hint": "Some nouns have irregular plurals", "explanation": "'child' becomes 'children'"},
                {"template": "Identify the verb: 'She _____ quickly.'", "type": "grammar", "actions": ["runs", "beautiful", "happy", "table"], "hint": "Find the action word", "explanation": "A verb expresses action or state of being"},
                {"template": "What is the opposite of '{word}'?", "type": "vocabulary", "words": ["happy", "fast", "big", "hot"], "hint": "Think of the meaning change", "explanation": "Opposites express contrary meanings"},
            ]
        
        # History templates
        elif "history" in subject_lower or "social studies" in subject_lower:
            return [
                {"template": "In what year did {event} happen?", "type": "fact", "events": ["World War II end", "Moon landing", "Independence"], "explanation": "Historical events have specific dates"},
                {"template": "Who was the first President of the USA?", "type": "fact", "answer": "George Washington", "explanation": "Washington served from 1789-1797"},
                {"template": "What was the main cause of {event}?", "type": "fact", "events": ["World War I", "American Civil War"], "explanation": "Multiple factors contribute to historical events"},
            ]
        
        # Default/generic templates
        return [
            {"template": "What is the main concept of {topic} in {chapter}?", "type": "concept", "hint": "Think about the key ideas", "explanation": "This tests understanding of core concepts"},
            {"template": "Explain the importance of {topic}.", "type": "explanation", "hint": "Consider practical applications", "explanation": "Importance lies in real-world applications"},
        ]
    
    def _fill_template(self, template: Dict, difficulty: int, question_type: str, q_num: int = 1, include_hints: bool = True, include_explanations: bool = True) -> Dict:
        """Fill in a template with random values, including hints and explanations"""
        
        t_type = template.get("type")
        params = template.get("params", {})
        
        # Arithmetic operations (add, subtract, multiply, divide)
        if t_type in ["arithmetic", "arithmetic2"]:
            a = random.randint(*params.get("a", (1, 10)))
            b = random.randint(*params.get("b", (1, 10)))
            operation = template.get("operation", "add")
            
            if operation == "add":
                answer = a + b
            elif operation == "subtract":
                answer = a - b
            elif operation == "multiply":
                answer = a * b
            elif operation == "divide":
                answer = a // b
            
            question_text = template["template"].format(a=a, b=b)
            
            wrong_options = [answer + random.randint(1, 5), answer - random.randint(1, max(1, answer))]
            wrong_options = [str(w) for w in wrong_options if w > 0]
            while len(wrong_options) < 3:
                wrong_options.append(str(random.randint(1, answer + 10)))
            
            options = [str(answer)] + wrong_options[:3]
            random.shuffle(options)
            
            return {
                "question_text": question_text,
                "question_type": question_type,
                "options": options,
                "correct_answer": str(answer),
                "explanation": template.get("explanation", f"{a} {operation} {b} = {answer}"),
                "hint": template.get("hint", f"Try {operation}ing {a} and {b}") if include_hints else "",
                "points": difficulty
            }
        
        # Triple operations
        elif t_type == "triple_add":
            a = random.randint(*params.get("a", (1, 10)))
            b = random.randint(*params.get("b", (1, 10)))
            c = random.randint(*params.get("c", (1, 10)))
            answer = a + b + c
            question_text = template["template"].format(a=a, b=b, c=c)
            options = [str(answer), str(answer + random.randint(1, 5)), str(answer - random.randint(1, max(1, answer - 1)))]
            random.shuffle(options)
            hint = template.get("hint", f"Try adding all three numbers") if include_hints else ""
            exp = template.get("explanation", f"{a} + {b} + {c} = {answer}") if include_explanations else ""
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": exp, "hint": hint, "points": difficulty}
        
        # Triple subtraction (without hints/explanation toggle)
        elif t_type == "triple_sub":
            a = random.randint(*params.get("a", (50, 100)))
            b = random.randint(*params.get("b", (10, 40)))
            c = random.randint(*params.get("c", (5, 20)))
            answer = a - b - c
            question_text = template["template"].format(a=a, b=b, c=c)
            options = [str(answer), str(answer + random.randint(1, 5)), str(answer + 5)]
            random.shuffle(options)
            hint = template.get("hint", f"Try subtracting {b} and {c} from {a}") if include_hints else ""
            exp = template.get("explanation", f"{a} - {b} - {c} = {answer}") if include_explanations else ""
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": exp, "hint": hint, "points": difficulty}
        
        # Mixed operations
        elif t_type == "mixed":
            a = random.randint(*params.get("a", (2, 5)))
            b = random.randint(*params.get("b", (3, 6)))
            c = random.randint(*params.get("c", (1, 10)))
            answer = a * b + c
            question_text = template["template"].format(a=a, b=b, c=c)
            options = [str(answer), str(answer + random.randint(1, 3)), str(answer - random.randint(1, 3))]
            random.shuffle(options)
            hint = template.get("hint", f"First multiply {a} and {b}, then add {c}") if include_hints else ""
            exp = template.get("explanation", f"{a} × {b} + {c} = {answer}") if include_explanations else ""
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": exp, "hint": hint, "points": difficulty}
        
        # Algebra
        elif t_type == "algebra":
            a = random.randint(*params.get("a", (1, 5)))
            b = random.randint(*params.get("b", (1, 10)))
            c = a * random.randint(1, 5) + b
            answer = random.randint(1, 5)
            c = a * answer + b
            question_text = template["template"].format(a=a, b=b, c=c)
            wrong = [answer + 1, answer - 1 if answer > 1 else answer + 2, answer + 2]
            options = [str(answer)] + [str(w) for w in wrong if w > 0][:3]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": f"x = {answer}", "points": difficulty}
        
        # Percentage
        elif t_type == "percentage":
            a = random.randint(*params.get("a", (10, 50)))
            b = random.randint(*params.get("b", (50, 200)))
            answer = (a * b) // 100
            question_text = template["template"].format(a=a, b=b)
            options = [str(answer), str(answer + 5), str(answer - 3)]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": f"{a}% of {b} = {answer}", "points": difficulty}
        
        # Geometry - perimeter
        elif t_type == "geometry":
            a = random.randint(*params.get("a", (5, 20)))
            b = random.randint(*params.get("b", (3, 15)))
            answer = 2 * (a + b)
            question_text = template["template"].format(a=a, b=b)
            options = [str(answer), str(answer + 4), str(answer - 2)]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": f"2 × ({a} + {b}) = {answer}", "points": difficulty}
        
        # Square root
        elif t_type == "sqrt":
            n = random.randint(*params.get("a", (4, 225)))
            root = int(n ** 0.5)
            if root * root == n:
                answer = root
            else:
                n = 16
                answer = 4
            question_text = template["template"].format(a=n)
            options = [str(answer), str(answer + 1), str(answer + 2)]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": f"√{n} = {answer}", "points": difficulty}
        
        # Power
        elif t_type == "power":
            a = random.randint(*params.get("a", (2, 5)))
            b = random.randint(*params.get("b", (2, 3)))
            answer = a ** b
            question_text = template["template"].format(a=a, b=b)
            options = [str(answer), str(answer + 2), str(answer - 1) if answer > 1 else str(answer + 1)]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": f"{a}^{b} = {answer}", "points": difficulty}
        
        # Average
        elif t_type == "average":
            a = random.randint(*params.get("a", (1, 20)))
            b = random.randint(*params.get("b", (5, 30)))
            c = random.randint(*params.get("c", (10, 40)))
            answer = (a + b + c) // 3
            question_text = template["template"].format(a=a, b=b, c=c)
            options = [str(answer), str(answer + 1), str(answer - 1) if answer > 1 else str(answer + 2)]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": f"({a} + {b} + {c}) / 3 = {answer}", "points": difficulty}
        
        # Fraction
        elif t_type == "fraction":
            a = random.randint(*params.get("a", (2, 10)))
            b = random.randint(*params.get("b", (2, 10)))
            # Try to simplify by finding GCD
            from math import gcd
            g = gcd(a, b)
            answer = f"{a // g}/{b // g}" if g > 1 else f"{a}/{b}"
            question_text = template["template"].format(a=a, b=b)
            options = [answer, f"{a}/{b}", f"{a+1}/{b}"]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": answer, "explanation": f"Simplified: {answer}", "points": difficulty}
        
        # LCM
        elif t_type == "lcm":
            a = random.randint(*params.get("a", (2, 10)))
            b = random.randint(*params.get("b", (2, 10)))
            from math import lcm
            answer = lcm(a, b)
            question_text = template["template"].format(a=a, b=b)
            options = [str(answer), str(answer + a), str(answer - b) if answer > b else str(answer + b)]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": f"LCM of {a} and {b} is {answer}", "points": difficulty}
        
        # HCF
        elif t_type == "hcf":
            a = random.randint(*params.get("a", (10, 50)))
            b = random.randint(*params.get("b", (10, 50)))
            from math import gcd
            answer = gcd(a, b)
            question_text = template["template"].format(a=a, b=b)
            options = [str(answer), str(answer + 5), str(answer + 10)]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": f"HCF of {a} and {b} is {answer}", "points": difficulty}
        
        # Decimal to percent
        elif t_type == "decimal_percent":
            a = round(random.uniform(*params.get("a", (0.1, 0.9))), 1)
            answer = int(a * 100)
            question_text = template["template"].format(a=a)
            options = [str(answer) + "%", str(answer + 10) + "%", str(answer - 10) + "%"]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer) + "%", "explanation": f"{a} = {answer}%", "points": difficulty}
        
        # Decimal division
        elif t_type == "decimal_div":
            a = random.randint(*params.get("a", (1, 50)))
            b = random.randint(*params.get("b", (2, 10)))
            answer = round(a / b, 2)
            question_text = template["template"].format(a=a, b=b)
            options = [str(answer), str(round(answer + 0.5, 2)), str(round(answer - 0.5, 2))]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": str(answer), "explanation": f"{a} / {b} = {answer}", "points": difficulty}
        
        # Vocabulary type
        elif t_type == "vocabulary":
            word = random.choice(template.get("words", ["happy", "big", "fast"]))
            opposites = {"happy": "sad", "big": "small", "fast": "slow", "hot": "cold", "good": "bad"}
            answer = opposites.get(word, "unknown")
            wrong_options = [w for w in ["happy", "sad", "big", "small"] if w != answer]
            options = [answer] + wrong_options[:3]
            random.shuffle(options)
            question_text = template["template"].format(word=word)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": answer, "explanation": template.get("explanation", f"Opposite of {word} is {answer}"), "points": difficulty}
        
        # Spelling type
        elif t_type == "spelling":
            word = random.choice(template.get("words", ["receive", "definite"]))
            answer = word
            wrong = ["recieve", "definate", "occurrance", "seperate"]
            options = [word] + wrong[:3]
            random.shuffle(options)
            question_text = template["template"]
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": answer, "explanation": template.get("explanation", f"Correct spelling is {word}"), "points": difficulty}
        
        # Grammar type
        elif t_type == "grammar":
            if "actions" in template:
                answer = random.choice(template["actions"])
                wrong = [a for a in template["actions"] if a != answer]
                options = [answer] + wrong[:3]
                random.shuffle(options)
                question_text = template["template"].format(action=answer)
            elif "nouns" in template:
                noun = random.choice(template["nouns"])
                plurals = {"child": "children", "mouse": "mice", "foot": "feet", "tooth": "teeth"}
                answer = plurals.get(noun, noun + "s")
                wrong = ["childs", "mouses", "foots", "toothes"][:3]
                options = [answer] + wrong
                random.shuffle(options)
                question_text = template["template"]
            else:
                options = ["Option A", "Option B", "Option C", "Option D"]
                answer = "Option A"
                question_text = template["template"]
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": answer, "explanation": template.get("explanation", "Check grammar rules"), "points": difficulty}
        
        # Fact type
        elif t_type == "fact":
            answer = template.get("answer", "Unknown")
            question_text = template["template"]
            if "events" in template:
                event = random.choice(template["events"])
                question_text = template["template"].format(event=event)
                # Generate different answers for different events
                answer_map = {
                    "World War II end": "1945",
                    "Moon landing": "1969",
                    "Independence": "varies by country",
                    "World War I": "1914-1918",
                    "American Civil War": "1861-1865"
                }
                answer = answer_map.get(event, "Unknown")
            options = [answer, "Option B", "Option C", "Option D"]
            random.shuffle(options)
            return {"question_text": question_text, "question_type": question_type, "options": options, "correct_answer": answer, "explanation": template.get("explanation", "This is a factual question"), "points": difficulty}
        
        else:
            return {
                "question_text": template["template"].format(topic="this", chapter="this"),
                "question_type": question_type,
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "correct_answer": "Option A",
                "explanation": "This question tests understanding of the topic.",
                "points": difficulty
            }
    
    def generate_from_content(
        self,
        content: str,
        subject: str = '',
        grade: str = '',
        difficulty: int = 1,
        question_count: int = 5,
        question_type: str = 'multiple_choice',
        include_hints: bool = True,
        include_explanations: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Generate questions from lesson content text.
        
        Args:
            content: The lesson content text to analyze and generate questions from
            subject: Subject name
            grade: Grade/class level
            difficulty: 1 (Easy), 2 (Medium), 3 (Hard)
            question_count: Number of questions to generate
            question_type: Type of questions
            include_hints: Whether to include hints
            include_explanations: Whether to include explanations
        
        Returns:
            List of question dictionaries
        """
        if not content or len(content.strip()) < 20:
            return self._generate_with_templates(
                subject, 'General', '', grade,
                difficulty, question_count, question_type,
                include_hints, include_explanations
            )
        
        # Try AI generation first for content-based questions
        if self.client and self.provider != 'template':
            try:
                return self._generate_from_content_ai(
                    content, subject, grade, difficulty,
                    question_count, question_type, include_hints, include_explanations
                )
            except Exception as e:
                print(f"AI content generation failed: {e}. Using keyword extraction.")
        
        # Fall back to keyword extraction + template
        return self._generate_from_keywords(
            content, subject, grade, difficulty,
            question_count, question_type, include_hints, include_explanations
        )
    
    def _generate_from_content_ai(
        self,
        content: str,
        subject: str,
        grade: str,
        difficulty: int,
        question_count: int,
        question_type: str,
        include_hints: bool = True,
        include_explanations: bool = True
    ) -> List[Dict[str, Any]]:
        """Generate questions using AI from content text"""
        
        difficulty_text = {1: "easy", 2: "medium", 3: "hard"}[difficulty]
        
        prompt = f"""Based on the following lesson content, generate {question_count} {question_type} questions for {grade} grade students studying {subject}.

Lesson Content:
{content[:2000]}

Requirements:
- Questions should be appropriate for {grade} grade
- {difficulty_text} difficulty level
- Each question should have clear correct answer
- Include hints and explanations

Return ONLY a JSON array with this exact structure:
[
  {{
    "question_text": "Question here?",
    "question_type": "{question_type}",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_answer": "Option A",
    "hint": "A brief hint to help the student",
    "explanation": "Explanation of why the answer is correct"
  }}
]

Make sure only the JSON array is returned, no other text."""

        if self.provider == 'openai':
            return self._generate_with_openai(prompt, question_type, difficulty, question_count)
        elif self.provider == 'anthropic':
            return self._generate_with_anthropic(prompt, question_type, difficulty, question_count)
        elif self.provider == 'gemini':
            return self._generate_with_gemini(prompt, question_type, difficulty, question_count)
        
        return self._generate_with_templates(subject, 'Content', '', grade, difficulty, question_count, question_type, include_hints, include_explanations)
    
    def _generate_from_keywords(
        self,
        content: str,
        subject: str,
        grade: str,
        difficulty: int,
        question_count: int,
        question_type: str,
        include_hints: bool = True,
        include_explanations: bool = True
    ) -> List[Dict[str, Any]]:
        """Generate questions by extracting key terms from content"""
        
        # Simple keyword extraction
        words = content.lower().split()
        # Find potential key terms (words that appear multiple times)
        word_freq = {}
        for word in words:
            word = ''.join(c for c in word if c.isalnum())
            if len(word) > 4:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Get top keywords
        keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        key_terms = [k[0].capitalize() for k in keywords]
        
        # Generate questions using keywords as topics
        key_terms_len = len(key_terms) if key_terms else 5
        for i in range(min(question_count, key_terms_len)):
            topic = key_terms[i] if i < len(key_terms) else f"Topic {i+1}"
            q = self._create_keyword_question(
                topic, subject, grade, difficulty, question_type,
                include_hints, include_explanations
            )
            questions.append(q)
        
        return questions
    
    def _create_keyword_question(
        self,
        keyword: str,
        subject: str,
        grade: str,
        difficulty: int,
        question_type: str,
        include_hints: bool,
        include_explanations: bool
    ) -> Dict[str, Any]:
        """Create a question based on a keyword"""
        
        # Generate based on subject
        subject_lower = subject.lower() if subject else ""
        
        if "math" in subject_lower:
            # Math questions
            a = random.randint(1, 20)
            b = random.randint(1, 20)
            answer = a + b
            options = [str(answer), str(answer + 1), str(answer + 2), str(answer - 1) if answer > 1 else str(answer + 3)]
            random.shuffle(options)
            
            return {
                "question_text": f"What is {a} + {b}?",
                "question_type": question_type,
                "options": options,
                "correct_answer": str(answer),
                "hint": "Add the two numbers" if include_hints else "",
                "explanation": f"{a} + {b} = {answer}" if include_explanations else "",
                "points": difficulty
            }
        else:
            # Generic questions about the keyword
            return {
                "question_text": f"What is {keyword}?",
                "question_type": question_type,
                "options": [f"The meaning of {keyword}", "A type of animal", "A number", "A color"],
                "correct_answer": f"The meaning of {keyword}",
                "hint": f"Think about what {keyword} means" if include_hints else "",
                "explanation": f"It relates to the lesson content about {keyword}" if include_explanations else "",
                "points": difficulty
            }

    def generate_game_content(
        self,
        game_type: str,
        subject: str,
        chapter: str,
        topic: str,
        grade: str,
        difficulty: int = 1,
        question_count: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Generate game content (questions for math games, etc.)
        """
        return self.generate_quiz_questions(
            subject=subject,
            chapter=chapter,
            topic=topic,
            grade=grade,
            difficulty=difficulty,
            question_count=question_count,
            question_type='multiple_choice'
        )


def generate_questions(
    subject: str,
    chapter: str,
    topic: str,
    grade: str,
    difficulty: int = 1,
    question_count: int = 5,
    question_type: str = 'multiple_choice',
    api_key: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Convenience function to generate questions.
    
    Usage:
        questions = generate_questions(
            subject="Mathematics",
            chapter="Addition",
            topic="Basic Addition",
            grade="Grade 1",
            difficulty=1,
            question_count=5
        )
    """
    generator = QuestionGenerator(api_key=api_key)
    return generator.generate_quiz_questions(
        subject=subject,
        chapter=chapter,
        topic=topic,
        grade=grade,
        difficulty=difficulty,
        question_count=question_count,
        question_type=question_type
    )
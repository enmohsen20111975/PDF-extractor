"""
Sample Data Module
==================

Contains sample quiz data for Grade 10 Math Unit 1 (Complex Numbers).
5 quizzes with 10 questions each as requested.

Author: Smart Education Team
"""

# ============================================================================
# SAMPLE DATA - Grade 10 Math Unit 1 (Complex Numbers)
# ============================================================================

SAMPLE_QUIZZES = [
    # Quiz 1: Daily Quiz - Basics
    {
        "title": "اختبار يومي 1 - الأعداد المركبة (أساسيات)",
        "grade": "grade-10",
        "subject": "math",
        "unit_number": 1,
        "lesson_id": 1,
        "quiz_type": "daily",
        "difficulty": "easy",
        "questions": [
            {
                "text": "ما هو الجزء الحقيقي للعدد المركب (3 + 4i)؟",
                "type": "multiple_choice",
                "correct": "3",
                "explanation": "الجزء الحقيقي هو 3 والجزء التخيلي هو 4",
                "options": [("3", True), ("4", False), ("3i", False), ("4i", False)]
            },
            {
                "text": "ما هو الجزء التخيلي للعدد المركب (5 - 2i)؟",
                "type": "multiple_choice",
                "correct": "-2",
                "explanation": "معامل i هو -2",
                "options": [("5", False), ("-2", True), ("2", False), ("-5", False)]
            },
            {
                "text": "العدد (2 + 0i) يساوي العدد الحقيقي 2",
                "type": "true_false",
                "correct": "صح",
                "explanation": "عندما يكون الجزء التخيلي صفراً، يكون العدد حقيقياً",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "ما هي الصورة القياسية للعدد المركب؟",
                "type": "multiple_choice",
                "correct": "a + bi",
                "explanation": "الصورة القياسية هي a + bi حيث a الجزء الحقيقي و b معامل i",
                "options": [("a + b", False), ("a + bi", True), ("ai + b", False), ("ab + i", False)]
            },
            {
                "text": "ما قيمة i²؟",
                "type": "multiple_choice",
                "correct": "-1",
                "explanation": "i² = -1 بحسب التعريف",
                "options": [("1", False), ("-1", True), ("i", False), ("-i", False)]
            },
            {
                "text": "العدد 7 هو عدد مركب",
                "type": "true_false",
                "correct": "صح",
                "explanation": "كل عدد حقيقي هو عدد مركب (7 = 7 + 0i)",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "ما مقلوب العدد المركب (1 + i)؟",
                "type": "multiple_choice",
                "correct": "(1 - i)/2",
                "explanation": "نضرب في المرافق ونقسم على مربع الطول",
                "options": [("1 - i", False), ("(1 - i)/2", True), ("(1 + i)/2", False), ("-1 - i", False)]
            },
            {
                "text": "ما مرافق العدد المركب (3 + 5i)؟",
                "type": "multiple_choice",
                "correct": "3 - 5i",
                "explanation": "مرافق a + bi هو a - bi",
                "options": [("3 + 5i", False), ("3 - 5i", True), ("-3 + 5i", False), ("-3 - 5i", False)]
            },
            {
                "text": "حاصل ضرب العدد المركب في مرافقه يساوي مربع طوله",
                "type": "true_false",
                "correct": "صح",
                "explanation": "(a + bi)(a - bi) = a² + b²",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "ما طول العدد المركب (3 + 4i)؟",
                "type": "multiple_choice",
                "correct": "5",
                "explanation": "الطول = √(3² + 4²) = √25 = 5",
                "options": [("7", False), ("5", True), ("25", False), ("1", False)]
            }
        ]
    },
    # Quiz 2: Daily Quiz - Operations
    {
        "title": "اختبار يومي 2 - عمليات على الأعداد المركبة",
        "grade": "grade-10",
        "subject": "math",
        "unit_number": 1,
        "lesson_id": 2,
        "quiz_type": "daily",
        "difficulty": "medium",
        "questions": [
            {
                "text": "ما ناتج (2 + 3i) + (4 + 5i)؟",
                "type": "multiple_choice",
                "correct": "6 + 8i",
                "explanation": "نجمع الأجزاء الحقيقية والتخيلية بشكل منفصل",
                "options": [("6 + 8i", True), ("6 + 15i", False), ("8 + 6i", False), ("2 + 8i", False)]
            },
            {
                "text": "ما ناتج (5 + 2i) - (3 + 4i)؟",
                "type": "multiple_choice",
                "correct": "2 - 2i",
                "explanation": "نطرح الأجزاء الحقيقية والتخيلية بشكل منفصل",
                "options": [("2 + 6i", False), ("2 - 2i", True), ("8 - 2i", False), ("-2 + 2i", False)]
            },
            {
                "text": "ما ناتج (2 + i) × (3 + 2i)؟",
                "type": "multiple_choice",
                "correct": "4 + 7i",
                "explanation": "نستخدم التوزيع: 6 + 4i + 3i + 2i² = 6 + 7i - 2 = 4 + 7i",
                "options": [("6 + 2i", False), ("4 + 7i", True), ("5 + 8i", False), ("6 + 7i", False)]
            },
            {
                "text": "ما ناتج (1 + i)²؟",
                "type": "multiple_choice",
                "correct": "2i",
                "explanation": "(1+i)² = 1 + 2i + i² = 1 + 2i - 1 = 2i",
                "options": [("2", False), ("2i", True), ("1 + 2i", False), ("0", False)]
            },
            {
                "text": "ما ناتج قسمة (6 + 8i) على (2 + 2i)؟",
                "type": "multiple_choice",
                "correct": "3.5 + 0.5i",
                "explanation": "نضرب البسط والمقام في مرافق المقام",
                "options": [("3 + 4i", False), ("3.5 + 0.5i", True), ("3 + i", False), ("4 + 2i", False)]
            },
            {
                "text": "الجمع على الأعداد المركبة إبدالي",
                "type": "true_false",
                "correct": "صح",
                "explanation": "a + bi + c + di = c + di + a + bi",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "الضرب على الأعداد المركبة تجميعي",
                "type": "true_false",
                "correct": "صح",
                "explanation": "(z₁ × z₂) × z₃ = z₁ × (z₂ × z₃)",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "ما العنصر المحايد للجمع في الأعداد المركبة؟",
                "type": "multiple_choice",
                "correct": "0",
                "explanation": "z + 0 = z لأي عدد مركب",
                "options": [("0", True), ("1", False), ("i", False), ("0 + i", False)]
            },
            {
                "text": "ما العنصر المحايد للضرب في الأعداد المركبة؟",
                "type": "multiple_choice",
                "correct": "1",
                "explanation": "z × 1 = z لأي عدد مركب",
                "options": [("0", False), ("1", True), ("i", False), ("1 + i", False)]
            },
            {
                "text": "ما ناتج (3 - 2i) + (-3 + 2i)؟",
                "type": "multiple_choice",
                "correct": "0",
                "explanation": "الأعداد المتقابلة مجموعها صفر",
                "options": [("0", True), ("6", False), ("4i", False), ("-6 + 4i", False)]
            }
        ]
    },
    # Quiz 3: Daily Quiz - Properties
    {
        "title": "اختبار يومي 3 - خواص الأعداد المركبة",
        "grade": "grade-10",
        "subject": "math",
        "unit_number": 1,
        "lesson_id": 3,
        "quiz_type": "daily",
        "difficulty": "medium",
        "questions": [
            {
                "text": "ما قيمة i³؟",
                "type": "multiple_choice",
                "correct": "-i",
                "explanation": "i³ = i² × i = -1 × i = -i",
                "options": [("i", False), ("-i", True), ("-1", False), ("1", False)]
            },
            {
                "text": "ما قيمة i⁴؟",
                "type": "multiple_choice",
                "correct": "1",
                "explanation": "i⁴ = (i²)² = (-1)² = 1",
                "options": [("i", False), ("-i", False), ("-1", False), ("1", True)]
            },
            {
                "text": "ما قيمة i¹⁰⁰؟",
                "type": "multiple_choice",
                "correct": "1",
                "explanation": "100 من مضاعفات 4، إذن i¹⁰⁰ = 1",
                "options": [("i", False), ("-i", False), ("-1", False), ("1", True)]
            },
            {
                "text": "مرافق مرافق العدد المركب يساوي العدد نفسه",
                "type": "true_false",
                "correct": "صح",
                "explanation": "مرافق (a - bi) = a + bi",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "ما مجموع (5 + 3i) ومرافقه؟",
                "type": "multiple_choice",
                "correct": "10",
                "explanation": "(5 + 3i) + (5 - 3i) = 10",
                "options": [("10", True), ("10 + 6i", False), ("6i", False), ("0", False)]
            },
            {
                "text": "ما حاصل ضرب (4 + 3i) في مرافقه؟",
                "type": "multiple_choice",
                "correct": "25",
                "explanation": "(4 + 3i)(4 - 3i) = 16 + 9 = 25",
                "options": [("7", False), ("25", True), ("12", False), ("16 - 9i²", False)]
            },
            {
                "text": "إذا كان z = 2 - 3i، فما قيمة z × مرافق z؟",
                "type": "multiple_choice",
                "correct": "13",
                "explanation": "z × z̄ = |z|² = 4 + 9 = 13",
                "options": [("13", True), ("5", False), ("-5", False), ("4 - 9i²", False)]
            },
            {
                "text": "العدد المركب الذي طوله 1 ومتجهه π/4 هو",
                "type": "multiple_choice",
                "correct": "(√2/2) + (√2/2)i",
                "explanation": "cos(π/4) + i·sin(π/4) = √2/2 + √2/2·i",
                "options": [("1 + i", False), ("(√2/2) + (√2/2)i", True), ("0 + i", False), ("1 + 0i", False)]
            },
            {
                "text": "العددان المركبان المتقابلان لهما نفس الطول",
                "type": "true_false",
                "correct": "صح",
                "explanation": "|z| = |-z|",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "ما قيمة i⁵ + i⁶ + i⁷ + i⁸؟",
                "type": "multiple_choice",
                "correct": "0",
                "explanation": "i + (-1) + (-i) + 1 = 0",
                "options": [("0", True), ("1", False), ("-1", False), ("i", False)]
            }
        ]
    },
    # Quiz 4: Unit Test
    {
        "title": "اختبار الوحدة الأولى - الأعداد المركبة (شامل)",
        "grade": "grade-10",
        "subject": "math",
        "unit_number": 1,
        "lesson_id": 1,
        "quiz_type": "unit_test",
        "difficulty": "hard",
        "questions": [
            {
                "text": "أوجد ناتج (2 + 3i)³",
                "type": "multiple_choice",
                "correct": "-46 + 9i",
                "explanation": "نحسب (2+3i)² = -5+12i، ثم نضرب في (2+3i)",
                "options": [("8 + 27i", False), ("-46 + 9i", True), ("-5 + 12i", False), ("46 - 9i", False)]
            },
            {
                "text": "ما الجذور التربيعية للعدد -16؟",
                "type": "multiple_choice",
                "correct": "±4i",
                "explanation": "√(-16) = ±4i",
                "options": [("±4", False), ("±4i", True), ("4i فقط", False), ("لا يوجد جذور", False)]
            },
            {
                "text": "حل المعادلة: x² + 4 = 0",
                "type": "multiple_choice",
                "correct": "x = ±2i",
                "explanation": "x² = -4، إذن x = ±√(-4) = ±2i",
                "options": [("x = 2", False), ("x = ±2i", True), ("x = 2i فقط", False), ("لا يوجد حل", False)]
            },
            {
                "text": "ما الصورة المثلثية للعدد المركب 1 + i؟",
                "type": "multiple_choice",
                "correct": "√2(cos 45° + i sin 45°)",
                "explanation": "الطول = √2، الزاوية = 45°",
                "options": [("1(cos 0° + i sin 0°)", False), ("√2(cos 45° + i sin 45°)", True), ("2(cos 90° + i sin 90°)", False), ("√2(cos 90° + i sin 90°)", False)]
            },
            {
                "text": "إذا كان z₁ = 2(cos 30° + i sin 30°) و z₂ = 3(cos 60° + i sin 60°)، فما z₁ × z₂؟",
                "type": "multiple_choice",
                "correct": "6(cos 90° + i sin 90°)",
                "explanation": "نضرب الأطوال ونجمع الزوايا",
                "options": [("5(cos 90° + i sin 90°)", False), ("6(cos 90° + i sin 90°)", True), ("6(cos 30° + i sin 30°)", False), ("6i", True)]
            },
            {
                "text": "صيغة دي موافر تستخدم لإيجاد قوى الأعداد المركبة",
                "type": "true_false",
                "correct": "صح",
                "explanation": "(cos θ + i sin θ)ⁿ = cos nθ + i sin nθ",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "ما الجذور المكعبة للوحدة؟",
                "type": "multiple_choice",
                "correct": "1, (-1 + i√3)/2, (-1 - i√3)/2",
                "explanation": "الجذور المكعبة للوحدة هي 1, ω, ω²",
                "options": [("1 فقط", False), ("1, i, -1", False), ("1, (-1 + i√3)/2, (-1 - i√3)/2", True), ("1, -1, i", False)]
            },
            {
                "text": "إذا كان |z| = 3 و arg(z) = 30°، فما z في الصورة الجبرية؟",
                "type": "multiple_choice",
                "correct": "(3√3/2) + (3/2)i",
                "explanation": "z = 3(cos 30° + i sin 30°) = 3(√3/2 + i/2)",
                "options": [("3 + 3i", False), ("(3√3/2) + (3/2)i", True), ("(√3/2) + (1/2)i", False), ("3√3 + 3i", False)]
            },
            {
                "text": "مجموع الجذور المكعبة للوحدة يساوي صفراً",
                "type": "true_false",
                "correct": "صح",
                "explanation": "1 + ω + ω² = 0",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "ما قيمة (1 + ω + ω²) حيث ω الجذر التكعيبي للوحدة؟",
                "type": "multiple_choice",
                "correct": "0",
                "explanation": "خاصية الجذور التكعيبية للوحدة",
                "options": [("1", False), ("0", True), ("-1", False), ("ω", False)]
            }
        ]
    },
    # Quiz 5: Final Model
    {
        "title": "اختبار نموذج نهائي - الأعداد المركبة",
        "grade": "grade-10",
        "subject": "math",
        "unit_number": 1,
        "lesson_id": 1,
        "quiz_type": "final_model",
        "difficulty": "hard",
        "questions": [
            {
                "text": "إذا كان z = (3 + 4i)/(5 - 12i)، فما |z|؟",
                "type": "multiple_choice",
                "correct": "1/13",
                "explanation": "نحسب طول البسط والطول المقام ونقسم",
                "options": [("1", False), ("1/13", True), ("5/13", False), ("7/13", False)]
            },
            {
                "text": "أوجد قيمة: (1 + i)⁸",
                "type": "multiple_choice",
                "correct": "16",
                "explanation": "(1+i)² = 2i، إذن (1+i)⁸ = (2i)⁴ = 16",
                "options": [("8i", False), ("16", True), ("16i", False), ("8", False)]
            },
            {
                "text": "حل المعادلة: x² - 2x + 5 = 0",
                "type": "multiple_choice",
                "correct": "x = 1 ± 2i",
                "explanation": "باستخدام القانون العام: x = (2 ± √(-16))/2 = 1 ± 2i",
                "options": [("x = 1 ± 2", False), ("x = 1 ± 2i", True), ("x = 2 ± i", False), ("لا يوجد حل", False)]
            },
            {
                "text": "ما ناتج (cos θ + i sin θ)ⁿ؟",
                "type": "multiple_choice",
                "correct": "cos nθ + i sin nθ",
                "explanation": "صيغة دي موافر",
                "options": [("cos θ + i sin θ", False), ("cos nθ + i sin nθ", True), ("cosⁿθ + i sinⁿθ", False), ("n(cos θ + i sin θ)", False)]
            },
            {
                "text": "إذا كان z₁ × z₂ = 10(cos 75° + i sin 75°) و z₁ = 2(cos 45° + i sin 45°)، فما z₂؟",
                "type": "multiple_choice",
                "correct": "5(cos 30° + i sin 30°)",
                "explanation": "نقسم الأطوال ونطرح الزوايا",
                "options": [("5(cos 30° + i sin 30°)", True), ("8(cos 30° + i sin 30°)", False), ("5(cos 120° + i sin 120°)", False), ("12(cos 30° + i sin 30°)", False)]
            },
            {
                "text": "العدد المركب الذي يمثل نقطة في الربع الرابع",
                "type": "multiple_choice",
                "correct": "3 - 2i",
                "explanation": "في الربع الرابع: الجزء الحقيقي موجب والتخيلي سالب",
                "options": [("-3 + 2i", False), ("-3 - 2i", False), ("3 - 2i", True), ("3 + 2i", False)]
            },
            {
                "text": "العدد 0 + 0i يمثل نقطة الأصل في المستوى المركب",
                "type": "true_false",
                "correct": "صح",
                "explanation": "نقطة الأصل (0, 0)",
                "options": [("صح", True), ("خطأ", False)]
            },
            {
                "text": "ما المسافة بين النقطتين (2, 3) و (5, 7) في المستوى المركب؟",
                "type": "multiple_choice",
                "correct": "5",
                "explanation": "المسافة = √[(5-2)² + (7-3)²] = √(9 + 16) = 5",
                "options": [("4", False), ("5", True), ("7", False), ("√7", False)]
            },
            {
                "text": "إذا كان arg(z) = π/2، فما قيمة z إذا كان طوله 2؟",
                "type": "multiple_choice",
                "correct": "2i",
                "explanation": "z = 2(cos π/2 + i sin π/2) = 2(0 + i) = 2i",
                "options": [("2", False), ("2i", True), ("-2", False), ("-2i", False)]
            },
            {
                "text": "ما قيمة (i - 1)/(i + 1)؟",
                "type": "multiple_choice",
                "correct": "i",
                "explanation": "نضرب البسط والمقام في (i - 1)",
                "options": [("1", False), ("i", True), ("-i", False), ("-1", False)]
            }
        ]
    }
]


def get_sample_quizzes():
    """
    Get the list of sample quizzes.
    
    Returns:
        list: List of sample quiz dictionaries
    """
    return SAMPLE_QUIZZES


def get_quiz_by_index(index: int):
    """
    Get a specific sample quiz by index.
    
    Args:
        index: Quiz index (0-4)
    
    Returns:
        dict: Quiz data or None if index out of range
    """
    if 0 <= index < len(SAMPLE_QUIZZES):
        return SAMPLE_QUIZZES[index]
    return None


def get_quiz_count():
    """
    Get the number of sample quizzes.
    
    Returns:
        int: Number of sample quizzes
    """
    return len(SAMPLE_QUIZZES)


def get_total_questions():
    """
    Get the total number of questions across all sample quizzes.
    
    Returns:
        int: Total question count
    """
    return sum(len(quiz['questions']) for quiz in SAMPLE_QUIZZES)

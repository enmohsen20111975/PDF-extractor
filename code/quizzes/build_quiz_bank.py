#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
QUIZ BANK BUILDER
================================================================================

Builds a massive quiz bank from official Egyptian Ministry curriculum.

This script:
1. Creates sample quizzes for all grades (10, 11, 12)
2. Creates quizzes for all major subjects
3. Uses proper curriculum-aligned questions
4. Supports multiple difficulty levels

Usage:
    python build_quiz_bank.py              # Build complete quiz bank
    python build_quiz_bank.py --grade 10   # Only grade 10
    python build_quiz_bank.py --stats      # Show current stats

Author: Smart Education Team
================================================================================
"""

import os
import sys
import argparse

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database.connection import QuizzesDatabase


# ============================================================================
# QUIZ DATA BY GRADE AND SUBJECT
# ============================================================================

QUIZ_BANK = {
    # ========================================================================
    # GRADE 10
    # ========================================================================
    "grade-10": {
        # --------------------------------------------------------------------
        # MATHEMATICS
        # --------------------------------------------------------------------
        "math": [
            {
                "title": "اختبار الوحدة الأولى - الأعداد المركبة",
                "unit_number": 1,
                "lesson_id": 1,
                "quiz_type": "unit_test",
                "difficulty": "medium",
                "questions": [
                    {"text": "ما قيمة i²؟", "type": "multiple_choice", "correct": "-1", "options": [("1", False), ("-1", True), ("i", False), ("-i", False)], "explanation": "i² = -1 بحسب التعريف"},
                    {"text": "ما مرافق العدد 3 + 4i؟", "type": "multiple_choice", "correct": "3 - 4i", "options": [("3 + 4i", False), ("3 - 4i", True), ("-3 + 4i", False), ("-3 - 4i", False)], "explanation": "مرافق a + bi هو a - bi"},
                    {"text": "ما طول العدد المركب 3 + 4i؟", "type": "multiple_choice", "correct": "5", "options": [("7", False), ("5", True), ("25", False), ("1", False)], "explanation": "الطول = √(9+16) = 5"},
                    {"text": "العدد 5 هو عدد مركب", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "كل عدد حقيقي هو عدد مركب"},
                    {"text": "ما ناتج (2+3i) + (4+5i)؟", "type": "multiple_choice", "correct": "6 + 8i", "options": [("6 + 8i", True), ("8 + 6i", False), ("6 + 15i", False), ("2 + 8i", False)], "explanation": "نجمع الأجزاء المتشابهة"},
                ]
            },
            {
                "title": "اختبار الوحدة الثانية - المعادلات",
                "unit_number": 2,
                "lesson_id": 2,
                "quiz_type": "unit_test",
                "difficulty": "medium",
                "questions": [
                    {"text": "حل المعادلة: x² - 9 = 0", "type": "multiple_choice", "correct": "x = ±3", "options": [("x = 3", False), ("x = ±3", True), ("x = 9", False), ("x = 0", False)], "explanation": "x² = 9، إذن x = ±3"},
                    {"text": "حل المعادلة: 2x + 6 = 0", "type": "multiple_choice", "correct": "x = -3", "options": [("x = 3", False), ("x = -3", True), ("x = 6", False), ("x = -6", False)], "explanation": "2x = -6، إذن x = -3"},
                    {"text": "المعادلة x² + 1 = 0 لها حلول حقيقية", "type": "true_false", "correct": "خطأ", "options": [("صح", False), ("خطأ", True)], "explanation": "x² = -1 ليس لها حل حقيقي"},
                    {"text": "ما جذري المعادلة: x² - 5x + 6 = 0؟", "type": "multiple_choice", "correct": "2, 3", "options": [("1, 6", False), ("2, 3", True), ("-2, -3", False), ("0, 5", False)], "explanation": "(x-2)(x-3) = 0"},
                    {"text": "المعادلة من الدرجة الثانية لها جذران على الأكثر", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "المعادلة من الدرجة الثانية لها جذران على الأكثر"},
                ]
            },
            {
                "title": "اختبار الوحدة الثالثة - الدوال",
                "unit_number": 3,
                "lesson_id": 3,
                "quiz_type": "unit_test",
                "difficulty": "hard",
                "questions": [
                    {"text": "ما مجال الدالة f(x) = 1/x؟", "type": "multiple_choice", "correct": "ℝ - {0}", "options": [("ℝ", False), ("ℝ - {0}", True), ("ℝ⁺", False), ("ℝ⁻", False)], "explanation": "لا يمكن القسمة على صفر"},
                    {"text": "ما مدى الدالة f(x) = x²؟", "type": "multiple_choice", "correct": "ℝ⁺ ∪ {0}", "options": [("ℝ", False), ("ℝ⁺ ∪ {0}", True), ("ℝ⁺", False), ("ℝ⁻", False)], "explanation": "مربع أي عدد حقيقي موجب أو صفر"},
                    {"text": "الدالة f(x) = x³ دالة زوجية", "type": "true_false", "correct": "خطأ", "options": [("صح", False), ("خطأ", True)], "explanation": "x³ دالة فردية لأن f(-x) = -f(x)"},
                    {"text": "الدالة f(x) = x² دالة زوجية", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "f(-x) = (-x)² = x² = f(x)"},
                    {"text": "ما نقطة تقاطع f(x) = 2x - 4 مع محور x؟", "type": "multiple_choice", "correct": "(2, 0)", "options": [("0, 0)", False), ("(2, 0)", True), ("(0, -4)", False), ("(4, 0)", False)], "explanation": "2x - 4 = 0 → x = 2"},
                ]
            }
        ],
        
        # --------------------------------------------------------------------
        # PHYSICS
        # --------------------------------------------------------------------
        "physics": [
            {
                "title": "اختبار الوحدة الأولى - الحركة",
                "unit_number": 1,
                "lesson_id": 1,
                "quiz_type": "unit_test",
                "difficulty": "medium",
                "questions": [
                    {"text": "ما وحدة قياس السرعة في النظام الدولي؟", "type": "multiple_choice", "correct": "m/s", "options": [("m/s", True), ("km/h", False), ("m/s²", False), ("N", False)], "explanation": "متر/ثانية هي وحدة السرعة"},
                    {"text": "التسارع هو معدل تغير السرعة مع الزمن", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "a = Δv/Δt"},
                    {"text": "ما قانون السرعة النهائية؟", "type": "multiple_choice", "correct": "v = v₀ + at", "options": [("v = v₀ + at", True), ("v = v₀t", False), ("v = at", False), ("v = v₀/t", False)], "explanation": "معادلة الحركة"},
                    {"text": "إذا تحرك جسم بسرعة ثابتة، فإن تسارعه يساوي صفر", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "التسارع هو تغير السرعة"},
                    {"text": "ما وحدة قياس التسارع؟", "type": "multiple_choice", "correct": "m/s²", "options": [("m/s", False), ("m/s²", True), ("N", False), ("J", False)], "explanation": "متر/ثانية²"},
                ]
            },
            {
                "title": "اختبار الوحدة الثانية - القوى",
                "unit_number": 2,
                "lesson_id": 2,
                "quiz_type": "unit_test",
                "difficulty": "medium",
                "questions": [
                    {"text": "ما قانون نيوتن الثاني؟", "type": "multiple_choice", "correct": "F = ma", "options": [("F = ma", True), ("F = mv", False), ("F = m/a", False), ("F = mg", False)], "explanation": "القوة = الكتلة × التسارع"},
                    {"text": "وحدة قياس القوة هي النيوتن", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "النيوتن (N) = kg·m/s²"},
                    {"text": "إذا كانت القوة 10N والكتلة 2kg، ما التسارع؟", "type": "multiple_choice", "correct": "5 m/s²", "options": [("5 m/s²", True), ("20 m/s²", False), ("0.2 m/s²", False), ("12 m/s²", False)], "explanation": "a = F/m = 10/2 = 5"},
                    {"text": "قانون نيوتن الأول ينص على أن الجسم الساكن يبقى ساكناً", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "ما لم تؤثر عليه قوة خارجية"},
                    {"text": "ما قوة الجاذبية على جسم كتلته 5kg؟ (g = 10)", "type": "multiple_choice", "correct": "50 N", "options": [("5 N", False), ("50 N", True), ("0.5 N", False), ("500 N", False)], "explanation": "W = mg = 5 × 10 = 50 N"},
                ]
            }
        ],
        
        # --------------------------------------------------------------------
        # CHEMISTRY
        # --------------------------------------------------------------------
        "chemistry": [
            {
                "title": "اختبار الوحدة الأولى - الذرة",
                "unit_number": 1,
                "lesson_id": 1,
                "quiz_type": "unit_test",
                "difficulty": "medium",
                "questions": [
                    {"text": "ما مكونات الذرة؟", "type": "multiple_choice", "correct": "بروتونات، نيوترونات، إلكترونات", "options": [("بروتونات فقط", False), ("بروتونات، نيوترونات، إلكترونات", True), ("إلكترونات فقط", False), ("نيوترونات فقط", False)], "explanation": "الذرة تتكون من البروتونات والنيوترونات في النواة والإلكترونات تدور حولها"},
                    {"text": "العدد الذري يساوي عدد البروتونات", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "العدد الذري Z = عدد البروتونات"},
                    {"text": "أين توجد البروتونات في الذرة؟", "type": "multiple_choice", "correct": "في النواة", "options": [("في النواة", True), ("حول النواة", False), ("في المستويات", False), ("في الأغلفة", False)], "explanation": "البروتونات والنيوترونات في النواة"},
                    {"text": "الإلكترونات سالبة الشحنة", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "شحنة الإلكترون = -1"},
                    {"text": "ما العدد الكتلي؟", "type": "multiple_choice", "correct": "عدد البروتونات + عدد النيوترونات", "options": [("عدد البروتونات", False), ("عدد الإلكترونات", False), ("عدد البروتونات + عدد النيوترونات", True), ("عدد النيوترونات", False)], "explanation": "A = p + n"},
                ]
            }
        ],
        
        # --------------------------------------------------------------------
        # BIOLOGY
        # --------------------------------------------------------------------
        "biology": [
            {
                "title": "اختبار الوحدة الأولى - الخلية",
                "unit_number": 1,
                "lesson_id": 1,
                "quiz_type": "unit_test",
                "difficulty": "easy",
                "questions": [
                    {"text": "ما العضو المسؤول عن إنتاج الطاقة في الخلية؟", "type": "multiple_choice", "correct": "الميتوكوندريا", "options": [("النواة", False), ("الميتوكوندريا", True), ("الريبوسومات", False), ("جهاز جولجي", False)], "explanation": "الميتوكوندريا هي محطة الطاقة"},
                    {"text": "الغشاء الخلوي يتحكم في دخول وخروج المواد", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "الغشاء نفاذي انتقائي"},
                    {"text": "أين توجد المادة الوراثية؟", "type": "multiple_choice", "correct": "النواة", "options": [("النواة", True), ("السيتوبلازم", False), ("الغشاء", False), ("الميتوكوندريا", False)], "explanation": "DNA في النواة"},
                    {"text": "الخلية النباتية تحتوي على جدار خلوي", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "جدار خلوي من السيليلوز"},
                    {"text": "ما وظيفة الريبوسومات؟", "type": "multiple_choice", "correct": "تصنيع البروتين", "options": [("إنتاج الطاقة", False), ("تصنيع البروتين", True), ("هضم المواد", False), ("تخزين المواد", False)], "explanation": "الريبوسومات تصنع البروتين"},
                ]
            }
        ],
        
        # --------------------------------------------------------------------
        # ARABIC LANGUAGE
        # --------------------------------------------------------------------
        "arabic": [
            {
                "title": "اختبار النحو - المعرب والمبني",
                "unit_number": 1,
                "lesson_id": 1,
                "quiz_type": "unit_test",
                "difficulty": "medium",
                "questions": [
                    {"text": "ما إعراب كلمة 'الطالب' في: جاء الطالبُ؟", "type": "multiple_choice", "correct": "فاعل مرفوع", "options": [("فاعل مرفوع", True), ("مبتدأ مرفوع", False), ("خبر مرفوع", False), ("مفعول به", False)], "explanation": "الطالب: فاعل مرفوع بالضمة"},
                    {"text": "الفعل الماضي مبني على الفتح", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "الفعل الماضي مبني"},
                    {"text": "ما إعراب 'الكتابَ' في: قرأتُ الكتابَ؟", "type": "multiple_choice", "correct": "مفعول به منصوب", "options": [("فاعل", False), ("مفعول به منصوب", True), ("مبتدأ", False), ("خبر", False)], "explanation": "مفعول به منصوب بالفتحة"},
                    {"text": "الاسم المفرد يرفع بالضمة", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "الضمة علامة الرفع"},
                    {"text": "ما نوع الجملة: العلمُ نورٌ؟", "type": "multiple_choice", "correct": "جملة اسمية", "options": [("جملة اسمية", True), ("جملة فعلية", False), ("شبه جملة", False), ("جملة شرطية", False)], "explanation": "تبدأ باسم"},
                ]
            }
        ]
    },
    
    # ========================================================================
    # GRADE 11
    # ========================================================================
    "grade-11": {
        "math": [
            {
                "title": "اختبار التفاضل - المشتقات",
                "unit_number": 1,
                "lesson_id": 1,
                "quiz_type": "unit_test",
                "difficulty": "hard",
                "questions": [
                    {"text": "ما مشتقة x²؟", "type": "multiple_choice", "correct": "2x", "options": [("x", False), ("2x", True), ("2x²", False), ("x²", False)], "explanation": "d/dx(x²) = 2x"},
                    {"text": "مشتقة sin(x) هي cos(x)", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "d/dx(sin x) = cos x"},
                    {"text": "ما مشتقة eˣ؟", "type": "multiple_choice", "correct": "eˣ", "options": [("xeˣ", False), ("eˣ", True), ("e", False), ("1", False)], "explanation": "d/dx(eˣ) = eˣ"},
                    {"text": "مشتقة ln(x) هي 1/x", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "d/dx(ln x) = 1/x"},
                    {"text": "ما مشتقة 3x³؟", "type": "multiple_choice", "correct": "9x²", "options": [("3x²", False), ("9x²", True), ("x²", False), ("9x", False)], "explanation": "d/dx(3x³) = 9x²"},
                ]
            }
        ],
        "physics": [
            {
                "title": "اختبار الكهرباء الساكنة",
                "unit_number": 1,
                "lesson_id": 1,
                "quiz_type": "unit_test",
                "difficulty": "hard",
                "questions": [
                    {"text": "ما قانون كولوم؟", "type": "multiple_choice", "correct": "F = kq₁q₂/r²", "options": [("F = kq₁q₂/r²", True), ("F = kq₁q₂/r", False), ("F = q₁q₂/r²", False), ("F = kr²/q₁q₂", False)], "explanation": "قوة التجاذب/التنافر"},
                    {"text": "الشحنات المتشابهة تتنافر", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "الموجب يتنافر مع الموجب"},
                    {"text": "ما وحدة الشحنة الكهربائية؟", "type": "multiple_choice", "correct": "كولوم", "options": [("نيوتن", False), ("كولوم", True), ("جول", False), ("فولت", False)], "explanation": "الكولوم (C)"},
                    {"text": "الشحنة السالبة تتجاذب مع الموجبة", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "الشحنات المختلفة تتجاذب"},
                    {"text": "ما المجال الكهربائي عند نقطة؟", "type": "multiple_choice", "correct": "E = F/q", "options": [("E = F/q", True), ("E = Fq", False), ("E = q/F", False), ("E = 1/Fq", False)], "explanation": "القوة لكل وحدة شحنة"},
                ]
            }
        ]
    },
    
    # ========================================================================
    # GRADE 12
    # ========================================================================
    "grade-12": {
        "math": [
            {
                "title": "اختبار التكامل - الأساسيات",
                "unit_number": 1,
                "lesson_id": 1,
                "quiz_type": "final_model",
                "difficulty": "hard",
                "questions": [
                    {"text": "ما تكامل x dx؟", "type": "multiple_choice", "correct": "x²/2 + C", "options": [("x² + C", False), ("x²/2 + C", True), ("2x + C", False), ("x/2 + C", False)], "explanation": "∫x dx = x²/2 + C"},
                    {"text": "تكامل sin(x) هو -cos(x)", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "∫sin x dx = -cos x + C"},
                    {"text": "ما تكامل eˣ؟", "type": "multiple_choice", "correct": "eˣ + C", "options": [("xeˣ + C", False), ("eˣ + C", True), ("e + C", False), ("1/eˣ + C", False)], "explanation": "∫eˣ dx = eˣ + C"},
                    {"text": "تكامل 1/x هو ln|x|", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "∫1/x dx = ln|x| + C"},
                    {"text": "ما تكامل 2x³؟", "type": "multiple_choice", "correct": "x⁴/2 + C", "options": [("2x⁴ + C", False), ("x⁴/2 + C", True), ("6x² + C", False), ("x⁴ + C", False)], "explanation": "∫2x³ dx = x⁴/2 + C"},
                ]
            }
        ],
        "physics": [
            {
                "title": "اختبار الفيزياء الحديثة",
                "unit_number": 1,
                "lesson_id": 1,
                "quiz_type": "final_model",
                "difficulty": "hard",
                "questions": [
                    {"text": "ما معادلة أينشتاين للطاقة؟", "type": "multiple_choice", "correct": "E = mc²", "options": [("E = mc²", True), ("E = mv²", False), ("E = ½mv²", False), ("E = mgh", False)], "explanation": "تكافؤ الطاقة والكتلة"},
                    {"text": "سرعة الضوء في الفراغ ثابتة", "type": "true_false", "correct": "صح", "options": [("صح", True), ("خطأ", False)], "explanation": "c ≈ 3 × 10⁸ m/s"},
                    {"text": "ما ظاهرة التأثير الكهروضوئي؟", "type": "multiple_choice", "correct": "انبعاث إلكترونات من سطح معدني", "options": [("انبعاث إلكترونات من سطح معدني", True), ("انعكاس الضوء", False), ("انكسار الضوء", False), ("تشتت الضوء", False)], "explanation": "أينشتاين فسرها"},
                    {"text": "الفوتون له كتلة سكون", "type": "true_false", "correct": "خطأ", "options": [("صح", False), ("خطأ", True)], "explanation": "الفوتون كتلته صفر"},
                    {"text": "ما ثابت بلانك؟", "type": "multiple_choice", "correct": "6.63 × 10⁻³⁴ J·s", "options": [("6.63 × 10⁻³⁴ J·s", True), ("3 × 10⁸ m/s", False), ("9.8 m/s²", False), ("6.67 × 10⁻¹¹ N·m²/kg²", False)], "explanation": "h = 6.63 × 10⁻³⁴"},
                ]
            }
        ]
    }
}


def build_quiz_bank(grade_filter: str = None, subject_filter: str = None):
    """
    Build the quiz bank from predefined data.
    
    Args:
        grade_filter: Only build for this grade (optional)
        subject_filter: Only build for this subject (optional)
    """
    print("\n" + "="*60)
    print("  BUILDING QUIZ BANK")
    print("="*60)
    
    db = QuizzesDatabase()
    db.connect()
    
    total_quizzes = 0
    total_questions = 0
    
    for grade, subjects in QUIZ_BANK.items():
        if grade_filter and grade != grade_filter:
            continue
            
        for subject, quizzes in subjects.items():
            if subject_filter and subject != subject_filter:
                continue
            
            print(f"\n{grade.upper()} - {subject.upper()}:")
            
            for quiz_data in quizzes:
                # Insert quiz
                quiz_id = db.insert_quiz(
                    title=quiz_data["title"],
                    grade=grade,
                    subject=subject,
                    unit_number=quiz_data["unit_number"],
                    lesson_id=quiz_data["lesson_id"],
                    quiz_type=quiz_data["quiz_type"],
                    difficulty=quiz_data["difficulty"],
                    number_of_questions=len(quiz_data["questions"])
                )
                
                # Insert questions
                for i, q in enumerate(quiz_data["questions"], 1):
                    question_id = db.insert_question(
                        quiz_id=quiz_id,
                        question_text=q["text"],
                        question_type=q["type"],
                        correct_answer=q["correct"],
                        explanation=q.get("explanation", ""),
                        order_num=i
                    )
                    
                    # Insert options
                    if "options" in q:
                        for opt_text, is_correct in q["options"]:
                            db.insert_option(question_id, opt_text, is_correct)
                
                total_quizzes += 1
                total_questions += len(quiz_data["questions"])
                print(f"  ✓ {quiz_data['title']} ({len(quiz_data['questions'])} questions)")
    
    db.close()
    
    print("\n" + "="*60)
    print(f"  TOTAL: {total_quizzes} quizzes, {total_questions} questions")
    print("="*60)


def show_stats():
    """Show current database statistics."""
    db = QuizzesDatabase()
    db.connect()
    stats = db.get_stats()
    db.close()
    
    print("\n" + "="*60)
    print("  CURRENT DATABASE STATISTICS")
    print("="*60)
    print(f"  Quizzes: {stats['quizzes']}")
    print(f"  Questions: {stats['questions']}")
    print(f"  Options: {stats['options']}")
    print("="*60)


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description='Build quiz bank from official curriculum'
    )
    parser.add_argument('--grade', '-g', help='Only build for this grade')
    parser.add_argument('--subject', '-s', help='Only build for this subject')
    parser.add_argument('--stats', action='store_true', help='Show current stats')
    parser.add_argument('--clear', action='store_true', help='Clear existing data first')
    
    args = parser.parse_args()
    
    if args.stats:
        show_stats()
    else:
        if args.clear:
            db = QuizzesDatabase()
            db.connect()
            db.clear_all_data()
            db.close()
        
        build_quiz_bank(args.grade, args.subject)
        show_stats()


if __name__ == "__main__":
    main()

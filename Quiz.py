import streamlit as st
import os
import json
import re
import pandas as pd
from datetime import datetime
from openpyxl import Workbook
from openai import OpenAI

# ---------- CONFIG ----------
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

st.set_page_config(page_title="AI Student Quiz Platform", layout="wide")
st.title("🎓 AI Learning & Assessment System")

# ---------- STUDENT INFO ----------
student_name = st.text_input("Enter Your Name")
topic = st.text_area("Enter Topic Prompt")

if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None

if "presentation" not in st.session_state:
    st.session_state.presentation = None

if "flashcards" not in st.session_state:
    st.session_state.flashcards = None

# ---------- GENERATE ----------
if st.button("Generate Learning Session") and student_name and topic:

    with st.spinner("Generating content..."):

        ai_prompt = f"""
Generate:

1) 20 presentation slides
2) 10 flashcards (conceptual, interview-style)
3) 10 MCQ quiz questions

Return JSON format:

{{
  "presentation": [{{"title":"","content":[],"notes":""}}],
  "flashcards":[{{"question":"","answer":""}}],
  "quiz":[{{"question":"","options":["","","",""],"answer":""}}]
}}

Topic:
{topic}
"""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": ai_prompt}]
        )

        content = response.choices[0].message.content

        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        parsed = json.loads(json_match.group())

        st.session_state.presentation = parsed["presentation"]
        st.session_state.flashcards = parsed["flashcards"]
        st.session_state.quiz_data = parsed["quiz"]

# ---------- TABS ----------
if st.session_state.quiz_data:

    tab1, tab2, tab3 = st.tabs(["📊 Presentation", "🧠 Flashcards", "📝 Quiz"])

    # ---------------- PRESENTATION ----------------
    with tab1:

        slides = st.session_state.presentation
        slide_index = st.number_input("Slide Number", 1, len(slides), 1)

        slide = slides[slide_index - 1]

        st.markdown(f"## {slide['title']}")
        for point in slide["content"]:
            st.write(f"- {point}")

        st.markdown("### Speaker Notes")
        st.write(slide["notes"])

    # ---------------- FLASHCARDS ----------------
    with tab2:

        for i, card in enumerate(st.session_state.flashcards):
            with st.expander(f"Flashcard {i+1}: {card['question']}"):
                st.write(card["answer"])

    # ---------------- QUIZ ----------------
    with tab3:

        user_answers = []
        score = 0
        quiz = st.session_state.quiz_data

        for i, q in enumerate(quiz):

            st.write(f"### Q{i+1}. {q['question']}")
            answer = st.radio(
                "Select Answer",
                q["options"],
                key=f"q{i}"
            )
            user_answers.append(answer)

        if st.button("Submit Quiz"):

            results = []

            for i, q in enumerate(quiz):
                correct = user_answers[i] == q["answer"]
                if correct:
                    score += 1

                results.append({
                    "Question": q["question"],
                    "Option A": q["options"][0],
                    "Option B": q["options"][1],
                    "Option C": q["options"][2],
                    "Option D": q["options"][3],
                    "User Answer": user_answers[i],
                    "Correct Answer": q["answer"],
                    "Result": "Correct" if correct else "Wrong"
                })

            results.append({
                "Question": "Marks Obtained",
                "Option A": "",
                "Option B": "",
                "Option C": "",
                "Option D": "",
                "User Answer": "",
                "Correct Answer": "",
                "Result": f"{score} / {len(quiz)}"
            })

            df = pd.DataFrame(results)

            filename = f"{student_name}_Quiz_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            df.to_excel(filename, index=False)

            st.success(f"Score: {score} / {len(quiz)}")
            st.download_button(
                label="Download Excel Result",
                data=open(filename, "rb").read(),
                file_name=filename,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
from openai import OpenAI
import json
import os
from groq import Groq
from dotenv import load_dotenv
load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
def analyze_resume(resume_text,user_goal):
    prompt=f"""You are a senior software engineer and hiring manager
    evaluate the resume based on the user;s goal
    User's goal: "{user_goal}"
    STRICT RULES:
    1.Extract only relevant information from the resume based on the user's goal.
    2.Identify the user's strengths and weaknesses based on the resume.
    3.Identify Real gaps
    4.Generate roadmap only for missing skills and knowledge based on the user's goal.
    5.Make output different based on user's goal and resume content.

    RETURN ONLY JSON:
    {{
    "skills":[],
    "missing_skills":[],
    "strengths":[],
    "weaknesses":[],
    "roadmap":[],
    "interview_questions":[]
    }}
    Resume:{resume_text}
    """
    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": """You are an expert resume analyzer and strict hiring manager. Return accurate, structured results.
                    You are an expert technical recruiter,
            ATS specialist, and professional career advisor.

            Analyze resumes carefully.
            Identify actual skills, missing skills,
            strengths, weaknesses, learning roadmaps,
            and relevant technical interview questions.

            Return valid JSON only.
            Do not include markdown code fences."""
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3
        )

        # Extract response text
        content = response.choices[0].message.content.strip()
        start=content.find('{')
        end=content.rfind('}')+1
        return json.loads(content[start:end])
    except Exception as e:
        return {
            "skills":[],
                "missing_skills":[],
                "strengths":[],
                "weaknesses":[],
                "roadmap":[],
                "interview_questions":[],
                "error": str(e)
        }

       

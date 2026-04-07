# ============================================================
# LAYER 2: Question Enrichment
# Takes user question + Layer 1 context
# Generates smart personalized sub-questions
# Uses HuggingFace API
# ============================================================

import os
import json
import requests
from dotenv import load_dotenv
from layer1 import load_graph, get_context

load_dotenv()

HF_API_KEY = os.getenv("HF_API_KEY")

# ─── HuggingFace API call ────────────────────────────────────
def call_hf(prompt):
    url = "https://router.huggingface.co/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {HF_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "meta-llama/Llama-3.1-8B-Instruct:cerebras",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 500
    }
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    result = response.json()
    return result["choices"][0]["message"]["content"]

    

# ─── Generate sub-questions ──────────────────────────────────
def generate_questions(user_question, context):
    # ── Detect question category first ───────────────────────
    q_lower = user_question.lower()
    is_travel    = any(w in q_lower for w in [
        "go to", "visit", "travel", "trip", "vacation", "holiday",
        "manali", "goa", "shimla", "tour", "trek", "flight", "hotel"
    ])
    is_finance   = any(w in q_lower for w in [
        "invest", "stock", "mutual fund", "crypto", "sip", "fd",
        "insurance", "buy house", "loan", "emi", "save"
    ])
    is_health    = any(w in q_lower for w in [
        "gym", "diet", "workout", "health", "weight", "fitness",
        "doctor", "medicine", "sleep", "stress"
    ])
    is_career    = any(w in q_lower for w in [
        "mba", "job", "salary", "switch", "skill", "course",
        "career", "promotion", "certification", "hire", "startup"
    ])

    # Build a category hint to inject into the prompt
    if is_travel:
        category_hint = "This is a TRAVEL question. Generate sub-questions about travel logistics, cost, best time to visit, and activities — NOT about career or work."
    elif is_finance:
        category_hint = "This is a FINANCE/INVESTMENT question. Generate sub-questions about financial options, risks, and returns."
    elif is_health:
        category_hint = "This is a HEALTH/FITNESS question. Generate sub-questions about fitness routines, diet, and health outcomes."
    elif is_career:
        category_hint = "This is a CAREER question. Generate sub-questions about career options, skills, salary, and opportunities."
    else:
        category_hint = "Generate sub-questions that directly address what the user is asking."

    prompt = f"""You are a helpful assistant that breaks down complex questions.

User Profile:
{context}

User Question: {user_question}

IMPORTANT: {category_hint}

Generate exactly 4 specific sub-questions that need to be researched to answer this question properly.
Make each sub-question specific to the user's profile where relevant.
Do NOT use generic questions — use the user's actual details.

Return ONLY a numbered list like this:
1. [sub-question 1]
2. [sub-question 2]
3. [sub-question 3]
4. [sub-question 4]"""

    try:
        print("🤖 Generating smart questions...")
        response = call_hf(prompt)

        # Parse numbered list
        questions = []
        for line in response.strip().split('\n'):
            line = line.strip()
            if line and line[0].isdigit() and '.' in line:
                question = line.split('.', 1)[1].strip()
                if question:
                    questions.append(question)

        if len(questions) >= 2:
            return questions[:4]
        else:
            return fallback_questions(user_question, context)

    except Exception as e:
        print(f"   ⚠️  AI failed: {e}")
        print("   → Using smart fallback questions...")
        return fallback_questions(user_question, context)

# ─── Fallback questions without API ──────────────────────────
def fallback_questions(user_question, context):
    # Parse context into dict
    ctx = {}
    for line in context.split('\n'):
        if ':' in line:
            key, value = line.split(':', 1)
            ctx[key.strip()] = value.strip()

    question_lower = user_question.lower()
    questions = []

    # ── Extract destination for travel questions ──────────────
    travel_destinations = [
        "manali", "goa", "shimla", "leh", "ladakh", "kerala",
        "rajasthan", "ooty", "darjeeling", "rishikesh", "jaipur",
        "mumbai", "bangalore", "delhi", "kolkata", "varanasi",
        "andaman", "spiti", "coorg", "munnar", "kodaikanal"
    ]
    destination = next((d for d in travel_destinations if d in question_lower), "the destination")

    # Travel related
    is_travel = any(w in question_lower for w in [
        "go to", "visit", "travel", "trip", "vacation", "holiday",
        "tour", "trek", "manali", "goa", "shimla", "should i go"
    ])
    if is_travel:
        city   = ctx.get('City', 'India')
        budget = ctx.get('Constraints', '').replace('Budget:', '').strip()

        questions = [
            f"Best time to visit {destination} — weather, crowds, and road conditions",
            f"How much does a trip to {destination} cost from {city} including travel and stay?",
            f"Top things to do and places to stay in {destination} for a weekend trip",
            f"Is {destination} safe and accessible right now in 2026?"
        ]

    # MBA related
    elif 'mba' in question_lower:
        name    = ctx.get('Name', 'the user')
        role    = ctx.get('Current Role', 'professional')
        salary  = ctx.get('Salary', '')
        city    = ctx.get('City', '')
        budget  = ctx.get('Constraints', '').replace('Budget:', '').strip()
        goal    = ctx.get('Goals', '')
        exp     = ctx.get('Experience', '')

        questions = [
            f"Is MBA worth it for a {role} with {exp} experience earning {salary}?",
            f"Which MBA programs are available {f'near {city}' if city else 'in India'} {f'under {budget}' if budget else ''}?",
            f"What is the PM conversion rate after MBA for software developers in India?",
            f"What are the alternatives to MBA for becoming a Product Manager in India?"
        ]

    # Job switch related
    elif any(w in question_lower for w in ['job', 'switch', 'company', 'career']):
        role   = ctx.get('Current Role', 'professional')
        salary = ctx.get('Salary', '')
        skills = ctx.get('Skills', '')
        city   = ctx.get('City', '')

        questions = [
            f"What is the average salary for {role} with similar skills ({skills}) in India?",
            f"Which companies are hiring {role} in {city} in 2025?",
            f"What skills should a {role} learn to get a higher paying job?",
            f"How to negotiate salary when switching jobs as a {role}?"
        ]

    # Salary related
    elif any(w in question_lower for w in ['salary', 'hike', 'raise', 'pay']):
        role = ctx.get('Current Role', 'professional')
        exp  = ctx.get('Experience', '')
        city = ctx.get('City', '')

        questions = [
            f"What is the market salary for {role} with {exp} experience in India?",
            f"How much salary hike can a {role} expect when switching jobs?",
            f"What skills increase salary the most for {role} in 2025?",
            f"How to negotiate a better salary package as a {role}?"
        ]

    # Skills related
    elif any(w in question_lower for w in ['learn', 'skill', 'course', 'certification']):
        role  = ctx.get('Current Role', 'professional')
        goal  = ctx.get('Goals', '')
        skills = ctx.get('Skills', '')

        questions = [
            f"What skills are most in demand for {role} in 2025?",
            f"Which online courses help transition from {role} to {goal}?",
            f"What certifications increase job opportunities for {role}?",
            f"How long does it take to learn the skills needed for {goal}?"
        ]

    # Generic fallback
    else:
        role = ctx.get('Current Role', 'professional')
        goal = ctx.get('Goals', user_question)

        questions = [
            f"What are the key requirements for {goal}?",
            f"What is the typical timeline to achieve {goal}?",
            f"What are the main challenges in achieving {goal} for a {role}?",
            f"What resources and steps are needed to achieve {goal}?"
        ]

    return questions

# ─── Main function ───────────────────────────────────────────
def enrich_question(user_question):
    print("\n" + "=" * 55)
    print("       🧠 LAYER 2: QUESTION ENRICHMENT")
    print("=" * 55)

    # Load profile from Layer 1
    graph   = load_graph()
    context = get_context(graph)

    if not context.strip():
        print("⚠️  No profile found! Run Layer 1 first.")
        return []

    print(f"\n📋 User Question: {user_question}")
    print(f"\n👤 Using profile:")
    print("-" * 40)
    print(context)
    print("-" * 40)

    # Generate sub-questions
    questions = generate_questions(user_question, context)

    print(f"\n✅ Generated {len(questions)} sub-questions:")
    print("-" * 40)
    for i, q in enumerate(questions, 1):
        print(f"  {i}. {q}")
    print("-" * 40)

    return questions

# ─── Run standalone ──────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "=" * 55)
    print("    🚀 PERSONAL LIFE OS — LAYER 2")
    print("=" * 55)

    question = input("\nEnter your question: ").strip()

    if question:
        questions = enrich_question(question)
        print(f"\n✅ Layer 2 complete — {len(questions)} questions ready for Layer 3!")
    else:
        print("No question entered!")
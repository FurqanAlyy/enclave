import re
RULES = {
 'Invoice': {'invoice': 5, 'amount due': 3, 'bill to': 2, 'payment terms': 2},
 'Receipt': {'receipt': 5, 'paid': 2, 'change': 1, 'cashier': 3},
 'Resume / CV': {'curriculum vitae': 5, 'resume': 4, 'experience': 2, 'skills': 2, 'education': 2},
 'Contract / Legal Document': {'agreement': 4, 'hereby': 2, 'parties': 2, 'termination': 3, 'contract': 4},
 'Bank Statement': {'bank statement': 5, 'account number': 3, 'opening balance': 3, 'closing balance': 3},
 'Medical Report': {'patient': 3, 'diagnosis': 4, 'laboratory': 2, 'medical': 3},
 'Academic Document': {'transcript': 5, 'grade': 2, 'semester': 3, 'university': 2, 'academic': 3},
 'General Report': {'report': 3, 'executive summary': 3, 'findings': 2, 'methodology': 2},
}
def classify(text):
    text = text.lower()
    scores = {category: sum(weight for word, weight in words.items() if re.search(r'\b'+re.escape(word)+r'\b', text)) for category, words in RULES.items()}
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    category, score = ranked[0]
    if score < 4 or score == ranked[1][1]: return {'category': 'Other', 'confidence': 0.0}
    return {'category': category, 'confidence': round(min(.98, (score / (score + 3)) * (1 - ranked[1][1]/(2*score))), 3)}

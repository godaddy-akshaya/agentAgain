import pandas as pd
import re
from collections import Counter
import json

def analyze_hosting_issues(csv_path):
    # Read the CSV file
    df = pd.read_csv(csv_path)
    
    # Basic statistics
    total_conversations = len(df)
    avg_summary_length = df['conversation_summary'].str.len().mean()
    
    # Filter for hosting-related conversations
    hosting_keywords = [
        'hosting', 'server', 'upload', 'wordpress', 'cpanel', 'bandwidth',
        'domain', 'ssl', 'website', 'site', 'database', 'backup', 'migration',
        'php', 'mysql', 'ftp', 'file manager', 'disk space'
    ]
    
    hosting_pattern = '|'.join(hosting_keywords)
    hosting_conversations = df[df['conversation_summary'].str.lower().str.contains(hosting_pattern, na=False)]
    relevant_conversations = len(hosting_conversations)
    
    # Extract common issues
    def extract_issues(text):
        # Look for patterns like "issue with...", "problem with...", "error in...", etc.
        issues = []
        if isinstance(text, str):
            # Split into sentences
            sentences = text.split('.')
            for sentence in sentences:
                if any(keyword in sentence.lower() for keyword in ['issue', 'problem', 'error', 'unable', 'failed', 'cannot', "can't"]):
                    issues.append(sentence.strip())
        return issues

    all_issues = []
    for summary in hosting_conversations['conversation_summary']:
        all_issues.extend(extract_issues(summary))
    
    # Count and rank issues
    issue_counter = Counter(all_issues)
    top_issues = issue_counter.most_common(3)
    
    # Analyze customer satisfaction with error handling
    try:
        avg_css_score = hosting_conversations['css_score'].mean() if 'css_score' in hosting_conversations.columns else None
    except Exception:
        avg_css_score = None
        
    try:
        avg_nps_score = hosting_conversations['nps_score'].mean() if 'nps_score' in hosting_conversations.columns else None
    except Exception:
        avg_nps_score = None
    
    # Calculate average interaction duration for hosting issues
    avg_duration = hosting_conversations['interaction_duration'].mean()
    
    # Analyze customer types
    customer_type_dist = hosting_conversations['customer_type_name'].value_counts()
    
    # Prepare the analysis results
    analysis = {
        'total_conversations': total_conversations,
        'avg_summary_length': avg_summary_length,
        'relevant_conversations': relevant_conversations,
        'top_issues': top_issues,
        'avg_css_score': avg_css_score,
        'avg_nps_score': avg_nps_score,
        'avg_duration': avg_duration,
        'customer_type_distribution': customer_type_dist.to_dict()
    }
    
    return analysis {
        "Data Context": {
            "total_conversations": total_conversations,
            "relevant_conversations": relevant_conversations,
            "avg_summary_length": avg_summary_length
        },
        "Top Issues": [{"issue": issue, "count": count} for issue, count in top_issues],
        "Customer Experience": {
            "avg_css_score": avg_css_score,
            "avg_nps_score": avg_nps_score,
            "avg_interaction_duration": avg_duration
        },
        "Customer Demographics": customer_type_dist.to_dict(),
        "Technical Analysis": {
            "most_common_regions": hosting_conversations['routing_report_region_2'].value_counts().head(3).to_dict()
        }
    }
    
    return analysis

if __name__ == "__main__":
    csv_path = "run_id_3e29e037-c4ca-475d-8148-186fb0a9d1b3.csv"
    analysis = analyze_hosting_issues(csv_path)
    print("\n=== Hosting Issues Analysis ===\n")
    print(json.dumps(analysis, indent=2))

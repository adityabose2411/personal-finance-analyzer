"""
personal_finance_analyzer.py

A simple Personal Finance Analyzer CLI program.
Features:
- Load transactions from a CSV (Date, Description, Amount, Category optional)
- Auto-categorize transactions using keyword rules if Category is missing
- Produce summaries: total income, total expenses, net savings, category breakdown
- Monthly aggregation
- Export summary to JSON and charts as PNG
- Example usage:
    python personal_finance_analyzer.py sample_transactions.csv
"""

import csv
import sys
from datetime import datetime
from collections import defaultdict, Counter
import json
import argparse
import os

import matplotlib.pyplot as plt  # matplotlib required by the notebook environment

# --- Simple keyword-based categorizer ---
KEYWORD_CATEGORIES = {
    'salary': 'Income',
    'payroll': 'Income',
    'uber': 'Transport',
    'ola': 'Transport',
    'taxi': 'Transport',
    'metro': 'Transport',
    'bus': 'Transport',
    'rent': 'Housing',
    'emi': 'Housing',
    'grocer': 'Groceries',
    'grocery': 'Groceries',
    'supermarket': 'Groceries',
    'flipkart': 'Shopping',
    'amazon': 'Shopping',
    'myntra': 'Shopping',
    'netflix': 'Entertainment',
    'spotify': 'Entertainment',
    'movie': 'Entertainment',
    'dining': 'Eating Out',
    'restaurant': 'Eating Out',
    'coffee': 'Eating Out',
    'hospital': 'Health',
    'pharmacy': 'Health',
    'insurance': 'Insurance',
    'electricity': 'Utilities',
    'water': 'Utilities',
    'internet': 'Utilities',
    'investment': 'Investment',
    'mutual': 'Investment',
    'bank': 'Transfer',
    'transfer': 'Transfer',
    'payment': 'Transfer'
}

def categorize(description):
    desc = (description or "").lower()
    for k, cat in KEYWORD_CATEGORIES.items():
        if k in desc:
            return cat
    return 'Other'

def read_transactions(csv_path):
    transactions = []
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            # Expecting Date, Description, Amount, Category (optional)
            date_str = r.get('Date') or r.get('date') or ''
            try:
                # try common formats
                dt = None
                for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%m/%d/%Y'):
                    try:
                        dt = datetime.strptime(date_str, fmt)
                        break
                    except:
                        dt = None
                if dt is None and date_str:
                    dt = datetime.fromisoformat(date_str)
            except Exception:
                # fallback: today's date
                dt = datetime.today()
            desc = r.get('Description') or r.get('description') or r.get('Narration') or ''
            amt_raw = r.get('Amount') or r.get('amount') or r.get('Amt') or '0'
            try:
                amt = float(amt_raw)
            except:
                # strip common currency symbols and commas
                try:
                    amt = float(amt_raw.replace(',','').replace('₹','').replace('$','').strip())
                except:
                    amt = 0.0
            cat = r.get('Category') or r.get('category') or ''
            if not cat or cat.strip() == '':
                cat = categorize(desc)
            transactions.append({
                'date': dt,
                'description': desc,
                'amount': amt,
                'category': cat
            })
    return transactions

def summarize(transactions):
    total_income = sum(t['amount'] for t in transactions if t['amount'] > 0)
    total_expense = sum(t['amount'] for t in transactions if t['amount'] < 0)
    net = total_income + total_expense  # expenses are negative
    cat_counter = defaultdict(float)
    monthly = defaultdict(float)
    for t in transactions:
        cat_counter[t['category']] += t['amount']
        mkey = t['date'].strftime('%Y-%m')
        monthly[mkey] += t['amount']
    # sort category breakdown by absolute magnitude
    cat_sorted = sorted(cat_counter.items(), key=lambda x: -abs(x[1]))
    monthly_sorted = sorted(monthly.items())
    return {
        'total_income': total_income,
        'total_expense': total_expense,
        'net': net,
        'by_category': cat_sorted,
        'by_month': monthly_sorted
    }

def save_summary_json(summary, out_path):
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, default=str, indent=2)

def plot_category_pie(summary, out_path):
    labels = [c for c,v in summary['by_category'] if v!=0]
    values = [abs(v) for c,v in summary['by_category'] if v!=0]
    if not values:
        return
    plt.figure(figsize=(6,6))
    plt.pie(values, labels=labels, autopct='%1.1f%%')
    plt.title('Spending by Category (absolute amounts)')
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()

def plot_monthly_trend(summary, out_path):
    months = [m for m,v in summary['by_month']]
    vals = [v for m,v in summary['by_month']]
    if not months:
        return
    plt.figure(figsize=(8,4))
    plt.plot(months, vals, marker='o')
    plt.xticks(rotation=45)
    plt.title('Monthly Net Cashflow')
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()

def main(csv_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    tx = read_transactions(csv_path)
    summary = summarize(tx)
    summary_path = os.path.join(out_dir, 'summary.json')
    save_summary_json(summary, summary_path)
    plot_category_pie(summary, os.path.join(out_dir, 'category_pie.png'))
    plot_monthly_trend(summary, os.path.join(out_dir, 'monthly_trend.png'))
    # Save a human-readable summary
    with open(os.path.join(out_dir, 'summary.txt'), 'w', encoding='utf-8') as f:
        f.write('Personal Finance Analyzer - Summary\n')
        f.write('---------------------------------\n\n')
        f.write(f"Total Income: {summary['total_income']:.2f}\n")
        f.write(f"Total Expense: {summary['total_expense']:.2f}\n")
        f.write(f"Net (Income + Expense): {summary['net']:.2f}\n\n")
        f.write('By Category:\n')
        for c,v in summary['by_category']:
            f.write(f"  {c}: {v:.2f}\n")
        f.write('\nBy Month:\n')
        for m,v in summary['by_month']:
            f.write(f"  {m}: {v:.2f}\n")
    print('Analysis complete. Outputs in', out_dir)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Personal Finance Analyzer')
    parser.add_argument('csv', help='Path to transactions CSV file')
    parser.add_argument('--out', default='output', help='Output directory')
    args = parser.parse_args()
    main(args.csv, args.out)

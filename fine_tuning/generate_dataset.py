"""
Generate synthetic banking compliance Q&A dataset for LoRA fine-tuning.
Run: python -m fine_tuning.generate_dataset
"""
import json
import random
from pathlib import Path

BANKING_QA_PAIRS = [
    {
        "instruction": "What KYC documents are required for opening a current account for a business?",
        "response": (
            "For opening a current account for a business entity, the following KYC documents are required:\n"
            "1. Certificate of Incorporation (for companies) or Partnership Deed (for partnerships)\n"
            "2. Memorandum and Articles of Association\n"
            "3. Board Resolution authorizing account opening and signatories\n"
            "4. PAN card of the entity\n"
            "5. Proof of registered office address (utility bill/rent agreement)\n"
            "6. KYC documents of all directors/partners (Aadhaar, PAN, photograph)\n"
            "7. GST registration certificate\n"
            "8. Latest audited financial statements\n\n"
            "As per RBI Master Direction on KYC, 2016, all documents must be verified against originals "
            "and certified copies must be retained."
        ),
    },
    {
        "instruction": "What is the maximum unsecured business loan amount a bank can sanction without collateral?",
        "response": (
            "Under RBI guidelines and standard banking policy:\n"
            "- Loans up to ₹10 lakhs under MSME category can be sanctioned without collateral under the CGTMSE scheme.\n"
            "- Under the Mudra loan scheme: Shishu (up to ₹50,000), Kishor (₹50,001 to ₹5 lakhs), "
            "Tarun (₹5 lakhs to ₹10 lakhs) — all collateral-free.\n"
            "- For larger unsecured business loans (₹10L to ₹50L), the bank applies internal credit scoring, "
            "requires minimum 3 years of business vintage, and a CIBIL score of 700+.\n"
            "- Loans exceeding ₹50 lakhs typically require collateral or a third-party guarantee.\n\n"
            "Each bank's credit policy may vary. The decision is subject to creditworthiness assessment, "
            "cash flow analysis, and applicable RBI prudential norms."
        ),
    },
    {
        "instruction": "What are the AML red flags a bank must watch for during a loan application?",
        "response": (
            "Under the Prevention of Money Laundering Act (PMLA) 2002 and RBI AML guidelines, "
            "the following are key red flags during loan application:\n\n"
            "1. Inconsistency between declared income and loan amount requested\n"
            "2. Multiple loan applications to different banks in a short period\n"
            "3. Unusual cash deposits shortly before loan repayment\n"
            "4. Reluctance to provide required KYC documentation\n"
            "5. Loan for a business with no clear operational history\n"
            "6. Third-party loan repayments from unrelated accounts\n"
            "7. Politically Exposed Persons (PEPs) without enhanced due diligence\n"
            "8. Customers on OFAC, UN sanctions, or RBI caution list\n"
            "9. Circular transactions between related entities\n"
            "10. Loan proceeds used for purposes inconsistent with the stated business\n\n"
            "Any suspicious transaction must be reported to the Financial Intelligence Unit (FIU-IND) "
            "within the prescribed timeline via Suspicious Transaction Reports (STRs)."
        ),
    },
    {
        "instruction": "What credit score is required for a personal loan approval?",
        "response": (
            "Credit score requirements for personal loans vary by bank, but industry standards are:\n\n"
            "- Score 750-900: Excellent — highest chance of approval, lowest interest rates (typically 10-13% p.a.)\n"
            "- Score 700-749: Good — approval likely with standard terms (13-16% p.a.)\n"
            "- Score 650-699: Fair — approval possible with stricter terms, lower loan amount, or co-applicant\n"
            "- Score 600-649: Poor — difficult to get approval; may require collateral or guarantor\n"
            "- Below 600: Very poor — most banks will reject; consider credit-builder products first\n\n"
            "The credit score is sourced from CIBIL, Experian, Equifax, or CRIF Highmark. "
            "Banks also evaluate income stability, existing EMI obligations (FOIR < 50%), "
            "and employment type before making the final decision."
        ),
    },
    {
        "instruction": "What is the RBI's guidelines on the Loan-to-Value ratio for home loans?",
        "response": (
            "As per RBI Master Circular on Housing Finance (updated guidelines):\n\n"
            "- Loan amount up to ₹30 lakhs: Maximum LTV = 90%\n"
            "- Loan amount ₹30 lakhs to ₹75 lakhs: Maximum LTV = 80%\n"
            "- Loan amount above ₹75 lakhs: Maximum LTV = 75%\n\n"
            "Additional requirements:\n"
            "- The LTV ratio must be computed based on the lower of: (a) actual cost of the property, "
            "or (b) market value assessed by an approved valuer.\n"
            "- Risk weight for LTV > 80% is 35%; for LTV > 90% (for loans up to ₹30L) is 50%.\n"
            "- Banks must maintain adequate provisioning as per IRACP norms.\n\n"
            "These norms aim to ensure financial stability and protect both lenders and borrowers "
            "from excessive leverage in the real estate market."
        ),
    },
    {
        "instruction": "What is Enhanced Due Diligence and when is it required?",
        "response": (
            "Enhanced Due Diligence (EDD) is a deeper level of customer verification required for "
            "high-risk customers, transactions, or relationships. As per RBI KYC Master Direction 2016:\n\n"
            "EDD is mandatory for:\n"
            "1. Politically Exposed Persons (PEPs) — domestic or foreign\n"
            "2. Non-face-to-face customers (online/remote onboarding)\n"
            "3. High-value transactions above ₹50 lakhs\n"
            "4. Correspondent banking relationships\n"
            "5. Customers from FATF non-compliant countries\n"
            "6. Complex or unusual transaction structures\n"
            "7. Shell companies or entities with unclear beneficial ownership\n\n"
            "EDD process includes:\n"
            "- Senior management approval for account opening\n"
            "- Collection of source of wealth and source of funds documentation\n"
            "- Ongoing enhanced monitoring of transactions\n"
            "- Periodic re-verification at shorter intervals (annually instead of every 2-8 years)\n"
            "- Board-level reporting on high-risk relationships"
        ),
    },
    {
        "instruction": "What is FOIR and what is the acceptable limit for retail loan approval?",
        "response": (
            "FOIR stands for Fixed Obligation to Income Ratio. It measures what percentage of a "
            "borrower's monthly income is already committed to existing EMIs and fixed obligations.\n\n"
            "Formula: FOIR = (Total Fixed Monthly Obligations / Gross Monthly Income) × 100\n\n"
            "Industry-standard acceptable limits:\n"
            "- Salaried individuals: FOIR ≤ 50-55% is generally acceptable\n"
            "- Self-employed/business: FOIR ≤ 60-65% (accounting for variable income)\n"
            "- After adding the proposed EMI, total FOIR must stay within limits\n\n"
            "Example: If income = ₹1 lakh/month and existing EMIs = ₹30,000,\n"
            "FOIR = 30%. A new EMI of ₹20,000 would bring FOIR to 50% — within acceptable range.\n\n"
            "Higher FOIR indicates over-leveraging and increases default risk. "
            "Banks typically reject applications where total FOIR exceeds 70%."
        ),
    },
    {
        "instruction": "What documents are required for AML compliance during a large cash transaction?",
        "response": (
            "For cash transactions above ₹10 lakhs (or equivalent in foreign currency), "
            "banks must comply with PMLA and RBI guidelines:\n\n"
            "Required documentation:\n"
            "1. Cash Transaction Report (CTR) — mandatory for transactions ≥ ₹10 lakhs; "
            "filed with FIU-IND within 15 days of the month-end\n"
            "2. Source of funds declaration from the customer\n"
            "3. Valid KYC documents (Aadhaar, PAN, passport as applicable)\n"
            "4. Purpose of transaction — supported by invoices, contracts, or business documents\n"
            "5. If cash is being deposited into a business account: GST invoice, sale receipts\n\n"
            "For suspicious large cash transactions:\n"
            "- Suspicious Transaction Report (STR) must be filed with FIU-IND within 7 days of "
            "generating suspicion (not of transaction date)\n"
            "- 'Tipping off' the customer is prohibited under PMLA\n"
            "- Internal escalation to MLRO (Money Laundering Reporting Officer) is mandatory\n\n"
            "Non-compliance can result in penalties under PMLA Section 13."
        ),
    },
    {
        "instruction": "What is the difference between NPA and SMA classification?",
        "response": (
            "Under RBI's IRACP (Income Recognition, Asset Classification, and Provisioning) norms:\n\n"
            "SMA — Special Mention Account (early warning signal):\n"
            "- SMA-0: Principal or interest overdue for 1-30 days\n"
            "- SMA-1: Principal or interest overdue for 31-60 days\n"
            "- SMA-2: Principal or interest overdue for 61-90 days\n\n"
            "NPA — Non-Performing Asset:\n"
            "- An asset is classified as NPA when principal or interest is overdue for MORE than 90 days\n"
            "- Sub-Standard Asset: NPA for less than or equal to 12 months\n"
            "- Doubtful Asset: Sub-standard for more than 12 months\n"
            "- Loss Asset: Asset where loss is identified but not fully written off\n\n"
            "Provisioning requirements:\n"
            "- SMA: No mandatory provisioning, but banks may make prudential provisions\n"
            "- Sub-Standard: 15% for secured, 25% for unsecured\n"
            "- Doubtful (1 year): 25% secured + 100% unsecured\n"
            "- Loss Assets: 100% provisioning\n\n"
            "Banks must report SMA-2 accounts to CRILC (Central Repository of Information on Large Credits) "
            "for accounts with aggregate exposure ≥ ₹5 crore."
        ),
    },
    {
        "instruction": "What are the RBI guidelines for MSME loan restructuring?",
        "response": (
            "RBI has issued several guidelines for MSME loan restructuring to support the sector:\n\n"
            "Key frameworks:\n"
            "1. One-Time Restructuring (OTR) — RBI allowed OTR for MSME loans up to ₹25 crore "
            "without downgrade to NPA classification (subject to conditions)\n"
            "2. Resolution Framework for COVID-19 related stress — eligible MSME accounts could be "
            "restructured without classification as NPA if they were Standard as on reference date\n\n"
            "Eligibility for standard restructuring:\n"
            "- Borrower classified as MSME under MSMED Act 2006\n"
            "- Account was Standard (not NPA) as on restructuring date\n"
            "- Borrower must be GST-registered (with exceptions for exempted categories)\n"
            "- Resolution plan must be implemented within 90 days of approval\n\n"
            "Restructuring options:\n"
            "- Extension of repayment period (tenor extension)\n"
            "- Conversion of working capital to term loan\n"
            "- Moratorium on principal (up to 2 years)\n"
            "- Reduction in interest rate (with justification)\n\n"
            "Banks must maintain 10% provision on restructured MSME accounts classified as Standard."
        ),
    },
]

# Additional variations for dataset augmentation
TEMPLATES = [
    "Explain the banking regulation regarding {topic}.",
    "What are the compliance requirements for {topic}?",
    "As a bank employee, how should I handle {topic}?",
    "What is the RBI guideline on {topic}?",
    "What documents are needed for {topic}?",
]

TOPICS = [
    "personal loan applications",
    "business loan disbursement",
    "KYC verification for NRIs",
    "credit card issuance",
    "home loan processing",
    "gold loan regulations",
    "forex transaction monitoring",
    "trade finance compliance",
    "digital lending guidelines",
    "co-lending arrangements",
]


def generate_dataset(output_path: str = "fine_tuning/banking_qa_dataset.jsonl", n_samples: int = 200):
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    records = []

    # Add curated pairs
    for pair in BANKING_QA_PAIRS:
        records.append({
            "messages": [
                {"role": "system", "content": "You are an expert banking compliance and risk analyst with deep knowledge of RBI regulations, KYC/AML guidelines, and banking credit policies."},
                {"role": "user", "content": pair["instruction"]},
                {"role": "assistant", "content": pair["response"]},
            ]
        })

    # Generate template-based variations
    for _ in range(min(n_samples - len(BANKING_QA_PAIRS), 100)):
        template = random.choice(TEMPLATES)
        topic = random.choice(TOPICS)
        question = template.format(topic=topic)
        base = random.choice(BANKING_QA_PAIRS)
        records.append({
            "messages": [
                {"role": "system", "content": "You are an expert banking compliance and risk analyst."},
                {"role": "user", "content": question},
                {"role": "assistant", "content": f"Regarding {topic}: {base['response'][:500]}..."},
            ]
        })

    with open(output_path, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Generated {len(records)} training samples → {output_path}")
    return records


if __name__ == "__main__":
    generate_dataset()

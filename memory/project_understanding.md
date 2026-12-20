---
name: project_understanding
description: Initial understanding of PaySheildAI project structure and key components
metadata:
  type: project
---

This is an integrated AI-powered fraud detection system for digital payments with four interconnected modules:

1. **Fraud Communication Detection** - Analyzes text communications for fraud indicators using NLP
2. **Sender and Receiver Transaction Fraud Detection** - Assesses transaction risk using hybrid rule-based and ML approaches
3. **Fake Payment Verification** - Verifies payment authenticity through screenshot analysis and trusted records
4. **Merchant Protection** - Provides merchant-facing tools for order management and fraud reporting

Key components identified:
- FastAPI backend with modular architecture
- SQLite database with multiple tables for users, transactions, risk profiles, etc.
- Machine learning models for fraud prediction (Random Forest)
- Tesseract OCR for payment screenshot analysis
- UPI/URL extraction and reputation lookup services

Critical issues identified:
1. Fragile ML model loading mechanism with hardcoded path assumptions
2. Environment configuration dependencies with no sane defaults
3. Database schema consistency across modules
4. Transaction status synchronization between different components
5. Limited error handling in payment verification flows

The system appears to be in pre-integration prototype stage with future phases involving real UPI provider integration and external permissions.
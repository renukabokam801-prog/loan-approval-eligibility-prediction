# loan-approval-eligibility-prediction
An end-to-end machine learning project for predicting loan approval eligibility and analyzing credit history. Includes data cleaning, exploratory data analysis, statistical hypothesis testing, feature engineering, model comparison, evaluation, and an interactive loan eligibility checker using Python and Streamlit.
# SmartLoan – Loan Approval Eligibility Prediction & Loan Guidance Application

**Behind every loan is a dream. Behind every smart decision is a brighter future.**

SmartLoan is a data science and fintech-oriented project designed to simplify the loan application journey. It combines machine learning-based loan status prediction with an interactive loan guidance application to help users understand loan requirements, assess their financial readiness and prepare for loan applications.

**Live Application:** https://smartloan2026.streamlit.app/

---

## 1. Problem Statement

Applying for a loan can be confusing for many people. Applicants often struggle to understand eligibility criteria, required documents, financial requirements and differences between banks.

Information is frequently scattered across multiple sources, making the process time-consuming and difficult to understand.

SmartLoan aims to address these challenges through a unified loan guidance platform.

## 2. Project Objectives

- Analyse historical loan application data.
- Identify patterns and factors associated with loan approval.
- Apply statistical techniques to understand relationships between features and loan status.
- Develop and evaluate machine learning classification models.
- Build an interactive application for loan guidance and readiness assessment.
- Explore the future potential of connecting borrowers and financial institutions through one platform.

## 3. Key Features

### Loan Exploration
Explore different loan categories, including:
- Education Loans
- Home Loans
- Personal Loans
- Vehicle Loans
- Business Loans

### Loan Readiness Checker
Provides three separate assessments:
- Financial Readiness
- Eligibility Readiness
- Document Readiness

### Machine Learning Model Lab
Allows users to enter loan-related information and receive a prediction from the trained machine learning model.

### My Reports
Provides access to the application's report-related functionality.

### Informational Resources
Helps users understand loan requirements and application preparation.

## 4. Dataset

The project uses the **Loan Prediction Problem dataset from Kaggle**.

- Total records: 614
- Original columns: 13
- Target variable: `Loan_Status`
- Target classes:
  - `Y` – Loan Approved
  - `N` – Loan Rejected

The dataset contains applicant information such as income, education, employment status, credit history, property area and loan details.

## 5. Methodology

The project follows a structured data science workflow:

1. Data Collection
2. Data Understanding
3. Data Cleaning and Missing Value Treatment
4. Exploratory Data Analysis (EDA)
5. Statistical Analysis
6. Feature Engineering
7. Data Preprocessing
8. Train-Test Splitting
9. Machine Learning Model Development
10. Model Evaluation
11. Application Integration

### Feature Engineering

Two additional features were created:

- `TotalIncome` = ApplicantIncome + CoapplicantIncome
- `LoanToIncomeRatio` = LoanAmount / TotalIncome

### Statistical Analysis

- Chi-square tests for categorical variables.
- Mann–Whitney U tests for numerical variables.
- Bonferroni correction for multiple statistical comparisons.
- Correlation analysis to examine relationships among numerical features.

## 6. Machine Learning Models

The following classification algorithms were explored:

- Logistic Regression
- Balanced Logistic Regression
- Random Forest Classifier

Model performance was evaluated using:

- Accuracy
- Precision
- Recall
- F1-score
- Confusion Matrix
- ROC Curve
- Precision-Recall Curve

### Selected Model

Standard Logistic Regression achieved an accuracy of **86.18%** on the held-out test set and was selected as the primary model in the model evaluation workflow.

## 7. Technologies and Libraries

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Pandas | Data manipulation and cleaning |
| NumPy | Numerical operations |
| Matplotlib | Data visualization |
| Seaborn | Statistical visualization |
| SciPy | Statistical hypothesis testing |
| Scikit-learn | Preprocessing, model training and evaluation |
| Streamlit | Interactive web application |
| Joblib | Saving and loading the trained model |
| Git and GitHub | Version control and project management |

## 8. Repository Structure

```text
loan-approval-eligibility-prediction/
│
├── app/                  # Streamlit application
├── data/                 # Dataset and processed data
├── docs/                 # Project documentation and presentation
├── images/               # Project visualizations
├── models/               # Saved machine learning models
├── notebooks/            # Data science notebooks
├── src/                  # Supporting source code
│
├── README.md             # Main project overview
└── .gitignore            # Files excluded from Git tracking
```

## 9. Project Documentation

Detailed project documentation and presentation are available in the [`docs/`](docs/) folder.

- [Project Documentation](docs/SmartLoan%20Documentation.pdf)
- [Project Presentation](docs/SmartLoan_Presentation_v2%20(1).pptx)

## 10. Future Scope

SmartLoan has the potential to evolve into a comprehensive fintech platform.

Future enhancements may include:

- Additional loan categories such as agricultural and gold loans.
- Bank partnerships and institution-specific eligibility comparisons.
- Interest rate, EMI, tenure and processing charge comparisons.
- Online loan applications and application tracking.
- Secure document submission and consent-based DigiLocker integration.
- Direct integration with financial institutions for streamlined loan processing.

These are proposed future enhancements and are not all part of the current implementation.

## 11. Important Disclaimer

SmartLoan is an academic project and an informational loan guidance application.

Machine learning predictions are based on historical dataset patterns and do not guarantee actual loan approval. Readiness assessments are guidance tools, not official bank eligibility decisions. SmartLoan is not a bank or lending institution.

## 12. Author

**B. Renuka**  
B.Tech – Artificial Intelligence and Machine Learning

**Project:** SmartLoan – Loan Approval Eligibility Prediction and Loan Guidance Application

---

*Making the loan journey simpler, smarter and more accessible.*

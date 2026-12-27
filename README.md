# 🌙 Zippto Night Owl Analytics

### Is Late-Night Delivery Profitable for a Quick-Commerce Business?

An end-to-end data analytics project investigating the financial and operational performance of late-night grocery delivery for Zippto, a 10-minute grocery delivery platform.

The project analyzes approximately **340,000 raw order records**, evaluates unit economics, answers 12 business questions, and measures the impact of a free-delivery experiment to determine whether late-night operations create sustainable business value.

**🚀 Live Dashboard:** [Zippto Night Owl Analytics](https://zippto-night-owl-22.streamlit.app/)

**💻 GitHub Repository:** [Zippto-Night-Owl](https://github.com/Pratish1603/Zippto-Night-Owl)

---

## 📌 Project Overview

Zippto is a fictional quick-commerce grocery delivery platform operating in the Indian market.

This project investigates whether operating a late-night delivery service is financially sustainable compared with regular daytime operations.

The analysis covers order performance, revenue, contribution margin, customer behavior, operational costs, and the impact of a free-delivery experiment.

Rather than focusing only on order growth, the project emphasizes profitability and the actual contribution each order generates for the business.

**Project Scope:**
- **Night delivery window:** 00:00–04:00 IST
- **Night Owl launch date:** 28 September 2026
- **Analysis period:** 28 September 2026 – 22 November 2026
- **Dataset:** Approximately 340,000 raw order records
- **Business focus:** Night versus day performance and unit economics

## 🎯 Business Objectives

- Evaluate night versus daytime order performance.
- Analyze Net GMV and revenue performance.
- Calculate contribution margin per order.
- Understand the cost of operating late-night deliveries.
- Identify city-level profitability differences.
- Analyze customer ordering behavior.
- Evaluate repeat customer performance.
- Investigate refunds and order quality.
- Measure the impact of a free-delivery experiment.
- Answer 12 important business questions using SQL and Python.
- Develop actionable recommendations for business decision-making.

## 🛠️ Technologies & Tools

| Technology | Purpose |
|---|---|
| Python | Data analysis and processing |
| Pandas | Data cleaning and manipulation |
| SQL | Business queries and analytical questions |
| Streamlit | Interactive dashboard development |
| Plotly | Data visualization |
| CSV | Analytical data storage |
| Git & GitHub | Version control and project management |

## 📊 Live Interactive Dashboard

Explore the deployed dashboard:

**[Open Zippto Night Owl Dashboard](https://zippto-night-owl-22.streamlit.app/)**

The dashboard presents business recommendations first, followed by the supporting analysis and evidence.

### Dashboard Sections

- **Explore:** Key performance indicators and order performance.
- **Where We Lose Money:** City-level profitability and contribution margin analysis.
- **Free-Delivery Test:** Experiment performance and statistical evaluation.
- **All 12 Answers:** Business questions with their analytical results.

Key metrics include:

- Night contribution margin per order.
- Day contribution margin per order.
- Night share of total orders.
- Weekly experiment performance.
- City-level night profitability.
- Free-delivery experiment results.

## 📁 Project Deliverables

The project is organized into seven analytical modules.

| Module | Deliverable | Focus |
|---|---|---|
| M1 | Data Quality Report | Data validation and cleaning |
| M2 | Unit Economics | Revenue, costs and contribution margin |
| M3 | 12 Business Questions | Business analysis and SQL queries |
| M4 | Experiment Analysis | Free-delivery experiment evaluation |
| M5 | Dashboard Documentation | Dashboard design and interpretation |
| M6 | CFO Memo | Financial recommendations |
| M7 | AI Judgment | Critical evaluation of AI-generated analysis |

Additional project components:

- Python-based data analysis.
- SQL business queries.
- Cleaned analytical datasets.
- Dashboard-ready output files.
- Experiment statistics and supporting analysis.

## 🧹 Data Cleaning & Preparation

The project processes approximately 340,000 raw order records and addresses several data quality challenges.

Major preparation steps include:

- Identifying and removing duplicate order records.
- Removing test orders.
- Handling inconsistent city names.
- Validating timestamps from different source systems.
- Handling mixed UTC and IST timestamps.
- Standardizing order information.
- Separating delivered, cancelled and refunded orders.
- Linking refund records to original orders.
- Preparing clean datasets for business analysis.

The objective was to establish reliable analytical data before calculating business metrics.

## 📈 Business Analysis

The project addresses 12 business questions covering important operational and financial areas.

The analysis includes:

1. Night versus day order performance.
2. Net GMV analysis.
3. City-level revenue performance.
4. Contribution margin comparison.
5. Night delivery profitability.
6. Customer ordering behavior.
7. Repeat customer analysis.
8. City-level night contribution margin.
9. Refund performance.
10. Duplicate order identification.
11. Timestamp and source-system quality.
12. Free-delivery experiment performance.

Each business question is supported by analytical results and corresponding SQL logic.

## 🧪 Experiment Analysis

An important part of the project is evaluating the impact of a free-delivery experiment.

The experiment compares customers assigned to two groups:

- **Free Delivery Group:** Customers assigned to the free-delivery treatment.
- **Control Group:** Customers assigned to the control group.

The analysis evaluates:

- Night orders per assigned customer.
- Experiment lift.
- Contribution per assigned customer.
- Contribution margin per order.
- Statistical significance.
- The trade-off between order growth and profitability.

The objective is to determine whether free delivery creates meaningful business value rather than simply increasing order volume.

## 💡 Key Business Recommendation

The dashboard highlights an important business conclusion:

**Night delivery is not yet financially sustainable, and free delivery should not be rolled out to all customers.**

The analysis recommends addressing cost-to-serve issues first, with particular attention to Hyderabad and Gurugram.

This demonstrates why business decisions should consider contribution margin and profitability rather than relying exclusively on order growth.

## 📂 Repository Structure

```text
Zippto-Night-Owl/
│
├── README.md
├── analysis.py
├── app.py
├── requirements.txt
│
├── data/
│
├── docs/
│
├── outputs/
│
├── sql/
│
├── M1_Data_Quality.pdf
├── M2_Unit_Economics.pdf
├── M3_12_Questions.pdf
├── M4_Experiment.pdf
├── M5_Dashboard.pdf
├── M6_CFO_Memo.pdf
└── M7_AI_Judgment.pdf
```

## 🚀 Run the Streamlit Dashboard Locally

Follow these steps to run the project on your local machine.

**1. Clone the repository**

```bash
git clone https://github.com/Pratish1603/Zippto-Night-Owl.git
```

**2. Navigate to the project directory**

```bash
cd Zippto-Night-Owl
```

**3. Install the required dependencies**

```bash
pip install -r requirements.txt
```

**4. Run the Streamlit application**

```bash
streamlit run app.py
```

The dashboard will open in your browser.

**Note:** The dashboard reads its analytical datasets from the `outputs/` directory. Keep the generated output files available when running the application.

To regenerate the analytical outputs, run:

```bash
python analysis.py
```

## 📚 Key Learning Outcomes

Through this project, I gained practical experience in:

- Cleaning and validating large datasets.
- Handling duplicate records and inconsistent timestamps.
- Performing exploratory data analysis.
- Writing SQL queries to answer business questions.
- Calculating revenue and contribution margin.
- Understanding unit economics.
- Evaluating controlled experiments.
- Applying statistical testing.
- Building interactive dashboards using Streamlit.
- Creating business-focused data visualizations.
- Translating analytical results into financial recommendations.
- Communicating findings to business stakeholders.

## 👨‍💻 Author

**Pratish1603**

Aspiring Data Analyst | Python | SQL | Power BI | Excel

- **GitHub:** [Pratish1603](https://github.com/Pratish1603)
- **Project Repository:** [Zippto-Night-Owl](https://github.com/Pratish1603/Zippto-Night-Owl)

---

*Zippto Night Owl Analytics — Turning operational data into meaningful business decisions.*

# Project Requirements (English Translation)

> Source: `docs/project_requirements_fr.pdf` (original French document).

## 1. Context and objectives

This project is part of the **Data Warehouse** course. The goal is to apply the theoretical concepts covered in class through the design and full implementation of a decision support system.

You must build a Data Warehouse that serves as the data source for a **Business Intelligence (BI)** solution, following the Data Warehousing best practices presented in the course material.

## 2. Learning outcomes

By the end of the project, the student should be able to:

- Define a decision‑making analysis topic
- Identify and use multiple data sources
- Design a multidimensional model (star, snowflake, or constellation)
- Implement a Data Warehouse using **PostgreSQL**
- Perform data cleaning with **Python Pandas**
- Implement an ETL process with **pygramETL**
- Build decision dashboards with **Matplotlib**
- Document and justify technical and methodological choices

## 3. Project topic

Each student is free to choose:

- The analysis topic (examples: sales, production, human resources, healthcare, transportation, education, sports, e‑commerce, climate, social networks, etc.)
- The data sources for the chosen topic
- The Key Performance Indicators (KPIs) shown on the dashboards

The topic must be relevant for decision analysis and must allow the definition of **facts**, **dimensions**, and measurable **indicators**.

## 4. Technical requirements (minimum)

### 4.1 Data Warehouse

- PostgreSQL implementation is mandatory
- Multidimensional modeling:
  - Star schema, snowflake schema, or constellation
- Fact and dimension tables must be clearly defined

### 4.2 ETL process

- The ETL process must be implemented with **pygramETL**
- You must reference the official documentation:
  - https://pygrametl.org/doc/quickstart/beginner.html
- ETL steps to cover:
  - Data extraction
  - Data transformation (cleaning, formatting, aggregation if needed)
  - Loading into the Data Warehouse

### 4.3 Reporting / dashboards

- Dashboards must be built with **Matplotlib**
- Must visualize the KPIs defined by the student
- Charts should be clear and interpretable (line charts, histograms, pie charts, etc.)

## 5. Expected deliverables

### 5.1 Written report (mandatory)

The report must be clear, well-structured, and include at least:

1. **Introduction**
   - Context and analysis topic
   - Project objectives
2. **Detailed description of the analysis topic**
   - Decision problem
   - Stakeholders
   - BI questions the system must answer
3. **Data Warehouse design**
   - Choice of schema type (star/snowflake/constellation)
   - Multidimensional model diagram
   - Description of fact and dimension tables
4. **Data sources**
   - Description of sources used
   - Data types (relational, files, web, etc.)
   - Data quality and limitations
5. **ETL process**
   - Detailed description of ETL steps
   - Justification for transformations
   - Global architecture
6. **Implementation**
   - Python code (ETL + visualization)
   - SQL scripts (if applicable)
7. **Dashboarding and analysis**
   - Presentation of dashboards
8. **Conclusion**
   - Project summary
   - Challenges encountered
   - Improvement perspectives

Any additional information demonstrating extra effort, creativity, and technical mastery is valued.

## 6. Evaluation criteria (minimum)

- Relevance of the analysis topic
- Quality of multidimensional modeling
- Correct functioning of the Data Warehouse
- Correct ETL implementation with pygramETL
- Quality of Matplotlib visualizations
- Clarity and structure of the report
- Respect of Data Warehouse course concepts

## 7. “Excellence” improvements (bonus)

Students aiming for an excellent grade can go beyond the minimum requirements by improving different stages of the project.

### 7.1 Diversity of data sources

Using multiple source types is rewarded, e.g.:

- Relational database
- CSV files
- TXT files
- Web scraping
- Public APIs

### 7.2 Diversity of ETL technologies

In addition to pygramETL, you may use:

- Talend
- SQL Server Integration Services (SSIS)
- Other relevant ETL tools

### 7.3 ETL automation

- Build an automated ETL pipeline
- Support:
  - Initial load
  - Incremental load
- Scheduling (scripts, scheduled tasks, etc.)

### 7.4 Diversity of reporting tools

In addition to Matplotlib, using other BI tools can improve the grade:

- Power BI
- Other BI visualization tools

## 8. General rules

- The project can be individual or done in pairs
- Any form of plagiarism is sanctioned
- Course concepts must be respected
- Code must be readable, commented, and well structured

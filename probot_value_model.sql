CREATE DATABASE IF NOT EXISTS probot_value_model;
USE probot_value_model;

CREATE TABLE IF NOT EXISTS Companies (
    company_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    wkn VARCHAR(50) UNIQUE,
    isin VARCHAR(50) UNIQUE,
    ticker VARCHAR(50) UNIQUE,
    sector VARCHAR(100),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS FinancialMetrics (
    metric_id INT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    period_year YEAR NOT NULL,  -- e.g., fiscal year
    eps DECIMAL(15, 4),         -- Earnings Per Share
    book_value DECIMAL(15, 4),  -- Book Value per Share
    revenue DECIMAL(15, 2),     -- Total Revenue
    net_income DECIMAL(15, 2),
    dividends DECIMAL(15, 4),   -- Dividends per Share
    other_metrics JSON,         -- Flexible field for additional metrics
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (company_id) REFERENCES Companies(company_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS QualitativeEvaluations (
    eval_id INT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    evaluation_date DATE NOT NULL,
    sustainability_score INT CHECK (sustainability_score BETWEEN 0 AND 100),
    governance_score INT CHECK (governance_score BETWEEN 0 AND 100),
    management_quality INT CHECK (management_quality BETWEEN 0 AND 100),
    competitive_advantage INT CHECK (competitive_advantage BETWEEN 0 AND 100),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (company_id) REFERENCES Companies(company_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS CalculatedValues (
    calc_id INT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    calculation_date DATE NOT NULL,
    profit_value DECIMAL(15, 4),
    bottom_value DECIMAL(15, 4),
    fair_value DECIMAL(15, 4),
    margin_of_safety DECIMAL(5, 2),
    assumptions JSON,               -- Stores assumptions used in calculations
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (company_id) REFERENCES Companies(company_id) ON DELETE CASCADE
);

CREATE INDEX idx_company_name ON Companies(name);
CREATE INDEX idx_financial_period ON FinancialMetrics(company_id, period_year);
CREATE INDEX idx_eval_date ON QualitativeEvaluations(company_id, evaluation_date);
CREATE INDEX idx_calc_date ON CalculatedValues(company_id, calculation_date);

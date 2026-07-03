# create_samples.ps1
Write-Host "Creating sample documents..." -ForegroundColor Green

# Ensure directories exist
New-Item -ItemType Directory -Force -Path "data\documents" | Out-Null

# Employee Handbook
@'
# Employee Handbook

## Welcome to Our Company

Welcome to our organization! We're committed to creating a positive and productive work environment.

## Code of Conduct

All employees are expected to:
- Treat colleagues with respect and professionalism
- Maintain confidentiality of company information
- Follow all company policies and procedures
- Report any violations to HR

## Working Hours

Standard working hours are 9:00 AM to 6:00 PM, Monday through Friday.
Flexible working arrangements may be approved by management.

## Leave Policy

Employees are entitled to:
- 20 days of paid annual leave
- 10 days of sick leave per year
- 3 days of bereavement leave
- 5 days of paternity leave
- 15 days of maternity leave

## Benefits

We offer comprehensive benefits including:
- Health insurance
- Dental and vision coverage
- 401(k) retirement plan with company match
- Professional development opportunities
- Wellness programs
'@ | Out-File -Encoding UTF8 "data\documents\employee_handbook.txt"

# Leave Policy
@'
# Company Leave Policy

## Annual Leave

All full-time employees are entitled to 20 days of paid annual leave per year.
- Leave must be approved by your manager
- Carryover of up to 5 days is allowed
- Leave should be taken within the calendar year

## Sick Leave

Sick leave is provided for personal illness or medical appointments:
- Up to 10 days per year
- Medical certificate required for 3+ consecutive days
- Unused sick leave does not carry over

## Special Leave

### Maternity Leave
- 15 weeks of paid maternity leave
- Additional 4 weeks unpaid available

### Paternity Leave
- 5 days of paid paternity leave
- Must be taken within 30 days of birth

### Bereavement Leave
- 3 days for immediate family
- 1 day for extended family

## Procedure

To apply for leave:
1. Submit request through HR portal
2. Get manager approval
3. HR will process the request
4. Update team calendar
'@ | Out-File -Encoding UTF8 "data\documents\leave_policy.txt"

# IT Security Policy
@'
# IT Security Policy

## Password Requirements

All employees must follow these password requirements:
- Minimum 12 characters
- Include uppercase, lowercase, numbers, and special characters
- Change password every 90 days
- Cannot reuse last 5 passwords

## Data Security

- All sensitive data must be encrypted
- Use company-approved cloud storage only
- Do not share passwords or credentials
- Report security incidents immediately

## Remote Access

- Use company VPN for remote access
- Two-factor authentication required
- Only use approved devices
- Secure your home network

## Email Usage

- Do not send sensitive information via email
- Be cautious of phishing attempts
- Report suspicious emails to IT
- Use encrypted email for confidential information
'@ | Out-File -Encoding UTF8 "data\documents\it_security_policy.txt"

# Sales Report
@'
# Quarterly Sales Report - Q4 2024

## Executive Summary
Total revenue: $12.4M (15% YoY growth)
Top performing region: North America ($5.2M)
Best performing product: Enterprise Pro ($3.8M)

## Regional Performance
- North America: $5.2M (22% YoY)
- Europe: $3.8M (12% YoY)
- Asia Pacific: $2.5M (18% YoY)
- Latin America: $0.9M (8% YoY)

## Product Performance
- Enterprise Pro: $3.8M (25% YoY)
- Business Standard: $2.9M (10% YoY)
- Premium Plus: $2.2M (18% YoY)
- Basic Edition: $1.5M (5% YoY)
- Custom Solutions: $2.0M (15% YoY)

## Key Metrics
- Customer Acquisition Cost: $450 (down 12%)
- Customer Lifetime Value: $4,200 (up 18%)
- Churn Rate: 3.2% (down 0.8%)
- Net Promoter Score: 72 (up 5 points)

## Outlook for Q1 2025
- Projected revenue: $13.5M
- New product launch: AI Analytics Suite
- Expansion into Middle East market
- Increased marketing budget: $1.2M
'@ | Out-File -Encoding UTF8 "data\documents\sales_report.txt"

Write-Host "✅ Sample documents created successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "Created files:" -ForegroundColor Yellow
Get-ChildItem "data\documents\*.txt" | ForEach-Object { Write-Host "  - $($_.Name)" }
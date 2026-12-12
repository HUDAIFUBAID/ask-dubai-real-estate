# examples.py - the example questions shown as buttons in the app.
# Their SQL was checked against the evaluation answer key, so they always
# give the right answer instantly and use none of the free AI quota.

EXAMPLES = [
    {
        "label": "Top 5 areas",
        "question": "Which 5 areas had the most sales?",
        "sql": "SELECT area, COUNT(*) AS sales FROM sales GROUP BY area ORDER BY sales DESC LIMIT 5",
    },
    {
        "label": "Typical villa price",
        "question": "What is the typical (median) price of a villa?",
        "sql": """SELECT AVG(price_aed) AS median_price_aed FROM (
  SELECT price_aed FROM sales WHERE property_sub_type = 'Villa' ORDER BY price_aed
  LIMIT 2 - (SELECT COUNT(*) FROM sales WHERE property_sub_type = 'Villa') % 2
  OFFSET (SELECT (COUNT(*) - 1) / 2 FROM sales WHERE property_sub_type = 'Villa'))""",
    },
    {
        "label": "Off-plan vs ready",
        "question": "How many off-plan vs ready sales were there?",
        "sql": "SELECT offplan_ready, COUNT(*) AS sales FROM sales GROUP BY offplan_ready ORDER BY sales DESC",
    },
    {
        "label": "Sales by month",
        "question": "How many sales were there in each complete month (Jan to Nov)?",
        # December is left out: the data stops on 7 December, so it would look like a crash
        "sql": "SELECT month_name, COUNT(*) AS sales FROM sales WHERE month < 12 GROUP BY month, month_name ORDER BY month",
    },
    {
        "label": "Cheapest areas per sqft",
        "question": "Which 5 areas with at least 500 sales have the lowest average price per sqft?",
        "sql": """SELECT area, ROUND(AVG(price_per_sqft)) AS avg_price_per_sqft FROM sales
GROUP BY area HAVING COUNT(*) >= 500 ORDER BY avg_price_per_sqft ASC LIMIT 5""",
    },
    {
        "label": "2-bed flats in JVC",
        "question": "What is the average price of a 2-bedroom flat in Jumeirah Village Circle?",
        "sql": """SELECT ROUND(AVG(price_aed)) AS avg_price_aed FROM sales
WHERE area = 'Jumeirah Village Circle' AND rooms = '2 B/R' AND property_sub_type = 'Flat'""",
    },
]

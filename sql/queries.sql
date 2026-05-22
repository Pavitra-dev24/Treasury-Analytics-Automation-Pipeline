-- Monthly average balance with MoM variance using LAG window function
WITH monthly AS (
    SELECT
        entity,
        strftime('%Y-%m', date)   AS year_month,
        ROUND(AVG(amount_usd), 2) AS avg_balance_usd
    FROM cash_positions
    GROUP BY entity, year_month
)
SELECT
    *,
    LAG(avg_balance_usd) OVER (PARTITION BY entity ORDER BY year_month) AS prior_month_avg,
    ROUND(
        (avg_balance_usd - LAG(avg_balance_usd) OVER (PARTITION BY entity ORDER BY year_month))
        * 100.0 / NULLIF(LAG(avg_balance_usd) OVER (PARTITION BY entity ORDER BY year_month), 0),
        2
    ) AS mom_variance_pct
FROM monthly
ORDER BY entity, year_month;


-- Anomaly screening using Z-score in SQL
WITH stats AS (
    SELECT
        entity,
        AVG(daily_delta_usd) AS mean_delta,
        SQRT(AVG(daily_delta_usd * daily_delta_usd) - AVG(daily_delta_usd) * AVG(daily_delta_usd)) AS std_delta
    FROM cash_positions
    WHERE daily_delta_usd IS NOT NULL
    GROUP BY entity
)
SELECT
    cp.date, cp.entity, ROUND(cp.amount_usd, 2) AS balance_usd,
    ROUND(cp.daily_delta_usd, 2) AS daily_delta,
    ROUND(ABS(cp.daily_delta_usd - s.mean_delta) / NULLIF(s.std_delta, 0), 3) AS z_score
FROM cash_positions cp
JOIN stats s ON cp.entity = s.entity
WHERE ABS(cp.daily_delta_usd - s.mean_delta) / NULLIF(s.std_delta, 0) > 2.5
ORDER BY z_score DESC;


-- FX exposure with cumulative running volume
SELECT
    date, entity, buy_currency, amount_usd,
    SUM(amount_usd) OVER (
        PARTITION BY entity, buy_currency
        ORDER BY date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_volume_usd
FROM fx_transactions
ORDER BY entity, buy_currency, date;


-- Instrument maturity ladder for liquidity planning
SELECT
    entity,
    CASE
        WHEN days_to_maturity <= 30  THEN '0-30 days'
        WHEN days_to_maturity <= 90  THEN '31-90 days'
        WHEN days_to_maturity <= 180 THEN '91-180 days'
        ELSE '180+ days'
    END AS maturity_bucket,
    COUNT(*)                           AS count,
    ROUND(SUM(principal_usd) / 1e6, 2) AS total_principal_usd_m
FROM treasury_instruments
WHERE status = 'ACTIVE'
GROUP BY entity, maturity_bucket
ORDER BY entity;

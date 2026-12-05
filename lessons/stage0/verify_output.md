# Verify what the agent made

Agents sound confident even when they are wrong. Trust the checks, not the message.

- **Tests pass:** `dbt build` is green, including new tests on keys.
- **Numbers reconcile:** totals match a source you trust.
- **Row counts make sense:** no fan-out from a bad join.
- **Diff is small:** read every changed line. Reject edits to files you did not ask about.
- **SQL is readable:** you could explain it to a reviewer without the agent.

```sql
-- quick fan-out check
select count(*), count(distinct order_id) from {{ ref('fct_orders') }};
```

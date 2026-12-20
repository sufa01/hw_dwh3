-- One complete business-date partition, including an empty result.
INSERT INTO datamart.delivery_stage
SELECT (f.moved_at AT TIME ZONE 'Europe/Moscow')::date,
       f.src_bk, f.dst_bk,
       count(*), sum(f.qty),
       count(f.dispatched_at),
       coalesce(sum(extract(epoch FROM (f.moved_at-f.dispatched_at))/60)
                FILTER (WHERE f.dispatched_at IS NOT NULL),0),
       CASE WHEN count(f.dispatched_at)=0 THEN NULL
            ELSE sum(extract(epoch FROM (f.moved_at-f.dispatched_at))/60)
                 FILTER (WHERE f.dispatched_at IS NOT NULL)/count(f.dispatched_at) END,
       count(*) FILTER (WHERE f.dispatched_at IS NOT NULL
                         AND f.moved_at-f.dispatched_at > interval '48 hours'),
       CASE WHEN count(f.dispatched_at)=0 THEN NULL
            ELSE count(*) FILTER (WHERE f.dispatched_at IS NOT NULL
                         AND f.moved_at-f.dispatched_at > interval '48 hours')::numeric
                 / count(f.dispatched_at) END
FROM dwh_detailed.fact_movement f
WHERE f.movement_type='transfer' AND f.src_type='dc' AND f.dst_type='pharmacy'
  AND (f.moved_at AT TIME ZONE 'Europe/Moscow')::date=%s::date
GROUP BY 1,2,3;

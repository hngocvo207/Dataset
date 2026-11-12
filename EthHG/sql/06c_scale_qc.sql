SELECT (SELECT COUNT(*) FROM `{P}.{DS}.seeds`) AS seeds,
       (SELECT COUNTIF(label = 1) FROM `{P}.{DS}.seeds`) AS pos_seeds,
       (SELECT COUNT(*) FROM `{P}.{DS}.seeds` s JOIN `{P}.{DS}.addr_activity` a USING (address)
        WHERE a.deg > {HUB_DEG}) AS hub_seeds_not_expanded,
       (SELECT COUNT(*) FROM `{P}.{DS}.nodes_hop1`) AS nodes_hop1,
       (SELECT COUNT(*) FROM `{P}.{DS}.node_set`) AS nodes_total,
       {NODE_MAX} AS node_max;

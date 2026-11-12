SELECT (SELECT count(*) FROM seeds) AS seeds,
       (SELECT count(*) FROM seeds WHERE label = 1) AS pos_seeds,
       (SELECT count(*) FROM seeds s JOIN addr_activity a USING (address) WHERE a.deg > {HUB_DEG}) AS hub_seeds_not_expanded,
       (SELECT count(*) FROM nodes_hop1) AS nodes_hop1,
       (SELECT count(*) FROM node_set) AS nodes_total,
       {NODE_MAX} AS node_max;

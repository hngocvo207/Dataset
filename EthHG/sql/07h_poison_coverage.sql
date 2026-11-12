-- Phục vụ quyết định có đưa địa chỉ lookalike vào đồ thị hay không.
SELECT (SELECT COUNTIF(label_type = 'poisoning') FROM `{P}.{SH}.labels`) AS poisoning_labels,
       (SELECT COUNT(*) FROM `{P}.{SH}.labels` l JOIN `{P}.{DS}.node_set` n USING (address)
        WHERE l.label_type = 'poisoning') AS poisoning_in_node_set,
       (SELECT COUNT(*) FROM `{P}.{DS}.e_poison`) AS poison_edges_in_graph;

SELECT AVG(node_cpu_utilization)
FROM SCHEMA("ContainerInsights", ClusterName, InstanceId, NodeName)
WHERE ClusterName = 'YOUR_CLUSTER_NAME'
GROUP BY NodeName

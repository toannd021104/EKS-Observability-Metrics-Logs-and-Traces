"""Author additional Terraform modules as JSON, with explicit resource ownership."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def write(name,d):
 p=ROOT/'labs'/name/'main.tf.json';p.write_text(json.dumps(d,indent=2)+'\n')
base={'terraform':{'required_version':'>= 1.10, < 2.0','required_providers':{'aws':{'source':'hashicorp/aws','version':'~> 6.0'}}},'provider':{'aws':{'region':'${var.region}'}},'variable':{'region':{'type':'string','default':'us-east-1'},'cluster_name':{'type':'string'}}}
import copy
alerts=copy.deepcopy(base);alerts['terraform']['required_providers']['archive']={'source':'hashicorp/archive','version':'~> 2.0'}
alerts['locals']={'namespace':'Workshop/EKS','group':'/aws/containerinsights/${var.cluster_name}/application'}
alerts['data']={'aws_caller_identity':{'current':{}},'aws_partition':{'current':{}},'archive_file':{'lambda':{'type':'zip','source_file':'${path.module}/handler.py','output_path':'${path.module}/handler.zip'}}}
alerts['resource']={
'aws_cloudwatch_log_metric_filter':{
'ca':{'name':'${var.cluster_name}-ca-errors','log_group_name':'${local.group}','pattern':'{ ($.kubernetes.container_name = "cluster-autoscaler") && ($.log = %^[EF][0-9]%) }','metric_transformation':{'name':'AutoscalerErrors','namespace':'${local.namespace}','value':'1','default_value':0}},
'app':{'name':'${var.cluster_name}-app-errors','log_group_name':'${local.group}','pattern':'{ $.data.severity = "ERROR" }','metric_transformation':{'name':'ApplicationErrors','namespace':'${local.namespace}','value':'1','default_value':0}}},
'aws_sns_topic':{'alarms':{'name':'${var.cluster_name}-alarms'}},
'aws_cloudwatch_metric_alarm':{
'ca':{'alarm_name':'${var.cluster_name}-ca-errors','namespace':'${local.namespace}','metric_name':'AutoscalerErrors','statistic':'Sum','period':60,'evaluation_periods':1,'datapoints_to_alarm':1,'threshold':0,'comparison_operator':'GreaterThanThreshold','treat_missing_data':'notBreaching','alarm_actions':['${aws_sns_topic.alarms.arn}']},
'app':{'alarm_name':'${var.cluster_name}-app-errors','namespace':'${local.namespace}','metric_name':'ApplicationErrors','statistic':'Sum','period':60,'evaluation_periods':1,'threshold':0,'comparison_operator':'GreaterThanThreshold','treat_missing_data':'notBreaching'},
'anomaly':{'alarm_name':'${var.cluster_name}-app-anomaly','comparison_operator':'GreaterThanUpperThreshold','evaluation_periods':2,'threshold_metric_id':'band','treat_missing_data':'notBreaching','metric_query':[{'id':'m1','return_data':True,'metric':{'namespace':'${local.namespace}','metric_name':'ApplicationErrors','period':300,'stat':'Sum'}},{'id':'band','expression':'ANOMALY_DETECTION_BAND(m1, 2)','label':'Expected band','return_data':True}]}},
'aws_cloudwatch_composite_alarm':{'service':{'alarm_name':'${var.cluster_name}-service-errors','alarm_rule':'ALARM("${aws_cloudwatch_metric_alarm.ca.alarm_name}") OR ALARM("${aws_cloudwatch_metric_alarm.app.alarm_name}")','alarm_actions':['${aws_sns_topic.alarms.arn}']}},
'aws_iam_role':{'lambda':{'name':'${var.cluster_name}-alarm-handler','assume_role_policy':json.dumps({'Version':'2012-10-17','Statement':[{'Effect':'Allow','Principal':{'Service':'lambda.amazonaws.com'},'Action':'sts:AssumeRole'}]})}},
'aws_cloudwatch_log_group':{'lambda':{'name':'/aws/lambda/${var.cluster_name}-alarm-handler','retention_in_days':7}},
'aws_iam_role_policy':{'lambda':{'role':'${aws_iam_role.lambda.id}','policy':'${jsonencode({Version="2012-10-17",Statement=[{Effect="Allow",Action=["logs:CreateLogStream","logs:PutLogEvents"],Resource="${aws_cloudwatch_log_group.lambda.arn}:*"}]})}'}},
'aws_lambda_function':{'handler':{'function_name':'${var.cluster_name}-alarm-handler','role':'${aws_iam_role.lambda.arn}','runtime':'python3.12','handler':'handler.handler','filename':'${data.archive_file.lambda.output_path}','source_code_hash':'${data.archive_file.lambda.output_base64sha256}','timeout':10,'depends_on':['aws_cloudwatch_log_group.lambda']}},
'aws_cloudwatch_event_rule':{'alarm':{'name':'${var.cluster_name}-alarm-state','event_pattern':'${jsonencode({source=["aws.cloudwatch"],"detail-type"=["CloudWatch Alarm State Change"],detail={alarmName=[aws_cloudwatch_metric_alarm.ca.alarm_name,aws_cloudwatch_metric_alarm.app.alarm_name],state={value=["ALARM"]}}})}'}},
'aws_cloudwatch_event_target':{'lambda':{'rule':'${aws_cloudwatch_event_rule.alarm.name}','arn':'${aws_lambda_function.handler.arn}'}},
'aws_lambda_permission':{'events':{'statement_id':'EventBridge','action':'lambda:InvokeFunction','function_name':'${aws_lambda_function.handler.function_name}','principal':'events.amazonaws.com','source_arn':'${aws_cloudwatch_event_rule.alarm.arn}'}},
'aws_cloudwatch_dashboard':{'lab':{'dashboard_name':'${var.cluster_name}','dashboard_body':'${jsonencode({widgets=[{type="metric",x=0,y=0,width=12,height=6,properties={region=var.region,title="Log-derived errors",metrics=[["Workshop/EKS","AutoscalerErrors"],["Workshop/EKS","ApplicationErrors"]],stat="Sum",period=60}},{type="metric",x=0,y=6,width=12,height=6,properties={region=var.region,title="Node CPU by node (CloudWatch mode)",metrics=[[{expression="SELECT AVG(node_cpu_utilization) FROM SCHEMA(\\"ContainerInsights\\", ClusterName, InstanceId, NodeName) WHERE ClusterName = \'${var.cluster_name}\' GROUP BY NodeName",id="q1"}]],period=60}}]})}'}}
}
alerts['output']={'sns_topic':{'value':'${aws_sns_topic.alarms.arn}'},'ca_alarm':{'value':'${aws_cloudwatch_metric_alarm.ca.alarm_name}'}}
write('alerts',alerts)
# Single-account storage route. Cross-account OAM and org centralization are separate exercises.
arc=copy.deepcopy(base);arc['data']={'aws_caller_identity':{'current':{}},'aws_partition':{'current':{}}};arc['locals']={'bucket':'${var.cluster_name}-${data.aws_caller_identity.current.account_id}-${var.region}-archive'}
arc['resource']={
'aws_s3_bucket':{'archive':{'bucket':'${local.bucket}','force_destroy':False}},
'aws_s3_bucket_public_access_block':{'archive':{'bucket':'${aws_s3_bucket.archive.id}','block_public_acls':True,'ignore_public_acls':True,'block_public_policy':True,'restrict_public_buckets':True}},
'aws_s3_bucket_server_side_encryption_configuration':{'archive':{'bucket':'${aws_s3_bucket.archive.id}','rule':{'apply_server_side_encryption_by_default':{'sse_algorithm':'AES256'}}}},
'aws_s3_bucket_lifecycle_configuration':{'archive':{'bucket':'${aws_s3_bucket.archive.id}','rule':{'id':'expire-lab','status':'Enabled','filter':{},'expiration':{'days':7},'abort_incomplete_multipart_upload':{'days_after_initiation':1}}}},
'aws_iam_role':{
'firehose':{'name':'${var.cluster_name}-firehose','assume_role_policy':json.dumps({'Version':'2012-10-17','Statement':[{'Effect':'Allow','Action':'sts:AssumeRole','Principal':{'Service':'firehose.amazonaws.com'}}]})},
'logs':{'name':'${var.cluster_name}-log-subscription','assume_role_policy':'${jsonencode({Version="2012-10-17",Statement=[{Effect="Allow",Action="sts:AssumeRole",Principal={Service="logs.amazonaws.com"},Condition={StringEquals={"aws:SourceAccount"=data.aws_caller_identity.current.account_id},ArnLike={"aws:SourceArn"="arn:${data.aws_partition.current.partition}:logs:${var.region}:${data.aws_caller_identity.current.account_id}:*"}}}]})}'}},
'aws_iam_role_policy':{
'firehose':{'role':'${aws_iam_role.firehose.id}','policy':'${jsonencode({Version="2012-10-17",Statement=[{Effect="Allow",Action=["s3:GetBucketLocation","s3:ListBucket","s3:ListBucketMultipartUploads"],Resource=aws_s3_bucket.archive.arn},{Effect="Allow",Action=["s3:AbortMultipartUpload","s3:GetObject","s3:PutObject"],Resource="${aws_s3_bucket.archive.arn}/*"}]})}'},
'logs':{'role':'${aws_iam_role.logs.id}','policy':'${jsonencode({Version="2012-10-17",Statement=[{Effect="Allow",Action=["firehose:PutRecord","firehose:PutRecordBatch"],Resource=aws_kinesis_firehose_delivery_stream.archive.arn}]})}'}},
'aws_kinesis_firehose_delivery_stream':{'archive':{'name':'${var.cluster_name}-archive','destination':'extended_s3','extended_s3_configuration':{'role_arn':'${aws_iam_role.firehose.arn}','bucket_arn':'${aws_s3_bucket.archive.arn}','prefix':'raw/!{timestamp:yyyy/MM/dd/HH}/','error_output_prefix':'errors/!{firehose:error-output-type}/','buffering_interval':60,'buffering_size':1,'compression_format':'UNCOMPRESSED'},'depends_on':['aws_iam_role_policy.firehose']}},
'aws_cloudwatch_log_subscription_filter':{'app':{'name':'${var.cluster_name}-archive','log_group_name':'/aws/containerinsights/${var.cluster_name}/application','filter_pattern':'','destination_arn':'${aws_kinesis_firehose_delivery_stream.archive.arn}','role_arn':'${aws_iam_role.logs.arn}','depends_on':['aws_iam_role_policy.logs']}},
'aws_glue_catalog_database':{'archive':{'name':'${replace(var.cluster_name,"-","_")}_archive'}},
'aws_glue_catalog_table':{'logs':{'name':'logs','database_name':'${aws_glue_catalog_database.archive.name}','table_type':'EXTERNAL_TABLE','parameters':{'EXTERNAL':'TRUE','classification':'json'},'storage_descriptor':{'location':'s3://${aws_s3_bucket.archive.id}/curated/','input_format':'org.apache.hadoop.mapred.TextInputFormat','output_format':'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat','ser_de_info':{'serialization_library':'org.openx.data.jsonserde.JsonSerDe'},'columns':[{'name':'event_id','type':'string'},{'name':'event_timestamp','type':'bigint'},{'name':'source_account','type':'string'},{'name':'log_group','type':'string'},{'name':'log_stream','type':'string'},{'name':'message','type':'string'}]}}},
'aws_athena_workgroup':{'lab':{'name':'${var.cluster_name}','force_destroy':True,'configuration':{'bytes_scanned_cutoff_per_query':100000000,'enforce_workgroup_configuration':True,'publish_cloudwatch_metrics_enabled':True,'result_configuration':{'output_location':'s3://${aws_s3_bucket.archive.id}/athena-results/','encryption_configuration':{'encryption_option':'SSE_S3'}}}}}
}
arc['output']={'bucket':{'value':'${aws_s3_bucket.archive.id}'},'database':{'value':'${aws_glue_catalog_database.archive.name}'},'workgroup':{'value':'${aws_athena_workgroup.lab.name}'}}
write('archive',arc)
mon=copy.deepcopy(base);mon['variable'].pop('cluster_name');mon['variable']['source_account_ids']={'type':'list(string)'}
mon['resource']={'aws_oam_sink':{'lab':{'name':'eks-observability-monitor'}},'aws_oam_sink_policy':{'lab':{'sink_identifier':'${aws_oam_sink.lab.id}','policy':'${jsonencode({Version="2012-10-17",Statement=[{Effect="Allow",Principal={AWS=var.source_account_ids},Action=["oam:CreateLink","oam:UpdateLink"],Resource="*",Condition={"ForAllValues:StringEquals"={"oam:ResourceTypes"=["AWS::CloudWatch::Metric","AWS::Logs::LogGroup"]}}}]})}'}}}
mon['output']={'sink_arn':{'value':'${aws_oam_sink.lab.arn}'}};write('oam/monitor',mon)
src=copy.deepcopy(base);src['variable'].pop('cluster_name');src['variable']['sink_arn']={'type':'string'}
src['resource']={'aws_oam_link':{'lab':{'sink_identifier':'${var.sink_arn}','label_template':'$AccountName','resource_types':['AWS::CloudWatch::Metric','AWS::Logs::LogGroup']}}};write('oam/source',src)

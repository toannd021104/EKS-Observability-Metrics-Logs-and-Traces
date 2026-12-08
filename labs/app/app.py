"""Two-hop Orders demo: structured stdout, Prometheus metrics and W3C trace context."""
import json
import os
import time
import uuid
from urllib.parse import urlencode

import requests
from flask import Flask, Response, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from opentelemetry import trace, propagate
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased
from opentelemetry.sdk.extension.aws.trace import AwsXRayIdGenerator
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.trace import Status, StatusCode, SpanKind

SERVICE = os.getenv('SERVICE_NAME', 'orders-api')
provider = TracerProvider(resource=Resource.create({'service.name': SERVICE, 'service.namespace': 'orders', 'deployment.environment.name': 'sandbox'}), id_generator=AwsXRayIdGenerator(), sampler=ParentBased(TraceIdRatioBased(float(os.getenv('TRACE_SAMPLE_RATIO', '1')))))
if os.getenv('EXPORT_TRACES', 'true').lower() == 'true':
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=os.getenv('OTEL_EXPORTER_OTLP_ENDPOINT', 'http://adot.observability.svc:4317'), insecure=True)))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer('orders-workshop')
app = Flask(__name__)
COUNT = Counter('orders_http_requests_total', 'Completed business HTTP requests', ['service', 'route', 'status'])
LATENCY = Histogram('orders_http_duration_seconds', 'Business request duration', ['service', 'route'], buckets=(.01,.05,.1,.25,.5,1,2,5))

def emit(severity, message, **fields):
    ctx = trace.get_current_span().get_span_context()
    print(json.dumps({'severity': severity, 'service': SERVICE, 'message': message,
        'trace_id': format(ctx.trace_id, '032x'), 'span_id': format(ctx.span_id, '016x'), **fields}), flush=True)

@app.get('/healthz')
def health():
    return jsonify(status='ok', service=SERVICE)

@app.get('/metrics')
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)

@app.route('/orders', methods=['POST'])
@app.route('/reserve', methods=['POST'])
def business():
    route = request.path
    started = time.monotonic()
    order_id = str(uuid.uuid4())
    # Extract W3C traceparent from the inbound hop. Never trust IDs as authorization.
    with tracer.start_as_current_span(route, context=propagate.extract(request.headers), kind=SpanKind.SERVER) as span:
        span.set_attribute('http.request.method', request.method)
        span.set_attribute('http.route', route)
        status = 200
        try:
            delay = min(max(float(request.args.get('delay', '0')), 0), 2)
            time.sleep(delay)
            if route == '/orders':
                with tracer.start_as_current_span('POST inventory /reserve', kind=SpanKind.CLIENT):
                    headers = {}; propagate.inject(headers)
                    url = os.getenv('INVENTORY_URL', 'http://inventory.orders.svc:8080') + '/reserve?' + urlencode({'fail': request.args.get('fail','0'), 'delay': request.args.get('downstream_delay','0')})
                    response = requests.post(url, headers=headers, timeout=6)
                    response.raise_for_status()
                result = {'order_id':order_id, 'inventory':response.json(), 'trace_id': format(span.get_span_context().trace_id,'032x')}
            else:
                if request.args.get('fail') == '1':
                    raise RuntimeError('Injected inventory failure')
                result = {'reserved':True, 'trace_id': format(span.get_span_context().trace_id,'032x')}
            emit('INFO','business request completed',route=route,order_id=order_id,status=status)
        except Exception as exc:
            status = 500
            span.record_exception(exc); span.set_status(Status(StatusCode.ERROR))
            emit('ERROR','business request failed',route=route,order_id=order_id,status=status,error=type(exc).__name__)
            result = {'error':'request failed', 'trace_id':format(span.get_span_context().trace_id,'032x')}
        finally:
            span.set_attribute('http.response.status_code',status)
            COUNT.labels(SERVICE,route,str(status)).inc(); LATENCY.labels(SERVICE,route).observe(time.monotonic()-started)
        return jsonify(result),status

if __name__ == '__main__':
    app.run(host='0.0.0.0',port=int(os.getenv('PORT','8080')),threaded=True)

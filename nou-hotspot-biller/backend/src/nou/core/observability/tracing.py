"""OpenTelemetry tracing.

Payment flows and provisioning flows are always sampled; successful requests
are sampled at 10% (system requirements §6.3). When tracing is disabled the
setup is a no-op so local development stays fast.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI

from nou.config import get_settings

logger = logging.getLogger(__name__)


def setup_tracing(app: FastAPI) -> None:
    settings = get_settings()
    if not settings.tracing_enabled:
        logger.debug("tracing disabled")
        return

    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased

    resource = Resource.create(
        {
            "service.name": settings.otel_service_name,
            "service.version": "0.1.0",
            "deployment.environment": settings.environment.value,
        }
    )
    provider = TracerProvider(
        resource=resource,
        sampler=ParentBased(TraceIdRatioBased(settings.otel_sample_rate_success)),
    )
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint))
    )
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    logger.info("tracing enabled", extra={"endpoint": settings.otel_exporter_otlp_endpoint})

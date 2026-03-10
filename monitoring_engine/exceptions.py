class MonitoringError(Exception):
    """Base exception for monitoring platform."""


class PluginLoadError(MonitoringError):
    """Raised when plugin loading fails."""


class AlertDeliveryError(MonitoringError):
    """Raised when alert delivery fails."""

class AppError(Exception):
  """Base application error."""

class ConfigurationError(AppError):
  """Invalid application configuration"""

class LifecycleError(AppError):
  """Application Lifecycle failure"""
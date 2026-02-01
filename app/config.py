from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    redis_url: str = "redis://localhost:6379"
    cache_ttl_seconds: int = 3600
    max_orders_per_request: int = 22
    app_title: str = "SmartLoad Optimization API"
    app_description: str = "Optimal truck load planning API for logistics platform"
    app_version: str = "1.0.0"
    host: str = "0.0.0.0"
    port: int = 8080
    debug: bool = False


class TruckSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_prefix="TRUCK_"
    )
    
    default_max_weight_lbs: int = 44000
    default_max_volume_cuft: int = 3000
    max_orders_per_truck: int = 22
    weight_unit: str = "lbs"
    volume_unit: str = "cuft"
    
    # Compatibility constraints
    require_same_route: bool = True
    allow_multiple_hazmat: bool = False
    max_hazmat_per_truck: int = 1
    
    # Performance settings
    optimization_timeout_seconds: int = 2
    enable_caching: bool = True
    cache_ttl_seconds: int = 3600
    
    # Strategy defaults
    default_strategy: str = "dp_bitmask"
    revenue_weight: float = 1.0
    weight_utilization_weight: float = 0.0
    volume_utilization_weight: float = 0.0


settings = Settings()
truck_settings = TruckSettings()

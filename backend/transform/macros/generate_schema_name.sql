{# Use custom schema names as-is (staging, marts) instead of analytics_staging, analytics_marts. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name else target.schema }}
{%- endmacro %}

'''
Agent tools for interacting with the Fabops system.
This module defines the tools that can be used by the LLM agent to interact with the Fab equipment data.'''

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_equipment_status",
            "description": "Query the current status of a Fab equipment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipment_name": {
                        "type": "string",
                        "description": "The equipment name, for example ETCH_01.",
                    }
                },
                "required": ["equipment_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_recent_alarms",
            "description": "Query recent alarms for a Fab equipment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipment_name": {
                        "type": "string",
                        "description": "The equipment name, for example ETCH_01.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of alarms to return.",
                        "default": 5,
                    },
                },
                "required": ["equipment_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_sensor_data",
            "description": "Query recent sensor data for a Fab equipment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipment_name": {
                        "type": "string",
                        "description": "The equipment name, for example ETCH_01.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of sensor records to return.",
                        "default": 5,
                    },
                },
                "required": ["equipment_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_maintenance_records",
            "description": "Query recent maintenance records for a Fab equipment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipment_name": {
                        "type": "string",
                        "description": "The equipment name, for example ETCH_01.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of maintenance records to return.",
                        "default": 5,
                    },
                },
                "required": ["equipment_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_recent_lots",
            "description": "Query recent production lots processed by a Fab equipment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "equipment_name": {
                        "type": "string",
                        "description": "The equipment name, for example ETCH_01.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of lots to return.",
                        "default": 5,
                    },
                },
                "required": ["equipment_name"],
            },
        },
    },
]
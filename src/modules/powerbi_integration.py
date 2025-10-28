"""
Power BI Integration Module
Handles integration with Microsoft Power BI for data visualization
"""

import requests
import json
from typing import List, Dict, Any, Optional
from .config_loader import get_config


class PowerBIIntegration:
    """Handles Power BI API integration for data visualization"""

    def __init__(self):
        """Initialize Power BI integration"""
        self.config = get_config()
        self.enabled = self.config.get('powerbi.enabled', False)

        if self.enabled:
            self.tenant_id = self.config.get('powerbi.tenant_id')
            self.client_id = self.config.get('powerbi.client_id')
            self.client_secret = self.config.get('powerbi.client_secret')
            self.workspace_id = self.config.get('powerbi.workspace_id')
            self.dataset_id = self.config.get('powerbi.dataset_id')

            self.access_token = None
            print("Power BI integration initialized")
        else:
            print("Power BI integration is disabled in configuration")

    def get_access_token(self) -> Optional[str]:
        """
        Get OAuth access token for Power BI API

        Returns:
            Access token or None if error
        """
        if not self.enabled:
            return None

        try:
            token_url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"

            data = {
                'grant_type': 'client_credentials',
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'scope': 'https://analysis.windows.net/powerbi/api/.default'
            }

            response = requests.post(token_url, data=data)
            response.raise_for_status()

            token_data = response.json()
            self.access_token = token_data['access_token']

            print("Successfully obtained Power BI access token")
            return self.access_token

        except Exception as e:
            print(f"Error getting Power BI access token: {e}")
            return None

    def push_data_to_dataset(self, table_name: str, data: List[Dict[str, Any]]) -> bool:
        """
        Push query results to Power BI dataset

        Args:
            table_name: Name of the table in Power BI dataset
            data: List of data rows to push

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            print("Power BI integration is disabled")
            return False

        if not self.access_token:
            self.get_access_token()

        if not self.access_token:
            print("Failed to get access token")
            return False

        try:
            url = f"https://api.powerbi.com/v1.0/myorg/groups/{self.workspace_id}/datasets/{self.dataset_id}/tables/{table_name}/rows"

            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }

            payload = {
                'rows': data
            }

            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()

            print(f"Successfully pushed {len(data)} rows to Power BI table '{table_name}'")
            return True

        except Exception as e:
            print(f"Error pushing data to Power BI: {e}")
            return False

    def create_visualization_request(self, data: List[Dict[str, Any]], chart_type: str = "table") -> Dict[str, Any]:
        """
        Create a visualization request for Power BI

        Args:
            data: Query results data
            chart_type: Type of chart (table, bar, line, pie)

        Returns:
            Visualization configuration
        """
        viz_config = {
            'data': data,
            'chart_type': chart_type,
            'config': {
                'width': 800,
                'height': 600,
                'interactive': True
            }
        }

        return viz_config

    def generate_dashboard_url(self, report_id: str = None) -> Optional[str]:
        """
        Generate URL to Power BI dashboard

        Args:
            report_id: Power BI report ID (optional)

        Returns:
            Dashboard URL or None if error
        """
        if not self.enabled:
            return None

        if report_id:
            url = f"https://app.powerbi.com/groups/{self.workspace_id}/reports/{report_id}"
        else:
            url = f"https://app.powerbi.com/groups/{self.workspace_id}/datasets/{self.dataset_id}"

        return url

    def visualize_query_results(self, query_results: List[Dict[str, Any]], table_name: str = "QueryResults") -> Dict[str, Any]:
        """
        Visualize query results in Power BI

        Args:
            query_results: Results from database query
            table_name: Name for the dataset table

        Returns:
            Dictionary with visualization info and status
        """
        result = {
            'success': False,
            'message': '',
            'dashboard_url': None,
            'data_pushed': False
        }

        if not self.enabled:
            result['message'] = "Power BI integration is disabled"
            return result

        if not query_results:
            result['message'] = "No data to visualize"
            return result

        # Push data to Power BI
        if self.push_data_to_dataset(table_name, query_results):
            result['data_pushed'] = True
            result['dashboard_url'] = self.generate_dashboard_url()
            result['success'] = True
            result['message'] = f"Data successfully pushed to Power BI. {len(query_results)} rows visualized."
        else:
            result['message'] = "Failed to push data to Power BI"

        return result

    def create_simple_html_table(self, data: List[Dict[str, Any]]) -> str:
        """
        Create a simple HTML table visualization as fallback

        Args:
            data: Query results

        Returns:
            HTML string with table
        """
        if not data:
            return "<p>No data to display</p>"

        # Get column names from first row
        columns = list(data[0].keys())

        html = """
        <style>
            table {
                border-collapse: collapse;
                width: 100%;
                margin: 20px 0;
            }
            th, td {
                border: 1px solid #ddd;
                padding: 12px;
                text-align: left;
            }
            th {
                background-color: #4CAF50;
                color: white;
            }
            tr:nth-child(even) {
                background-color: #f2f2f2;
            }
        </style>
        <table>
            <thead>
                <tr>
        """

        # Add headers
        for col in columns:
            html += f"<th>{col}</th>"

        html += """
                </tr>
            </thead>
            <tbody>
        """

        # Add data rows
        for row in data:
            html += "<tr>"
            for col in columns:
                html += f"<td>{row[col]}</td>"
            html += "</tr>"

        html += """
            </tbody>
        </table>
        """

        return html


def test_powerbi():
    """Test Power BI integration"""
    pbi = PowerBIIntegration()

    print("\n=== Power BI Integration Test ===\n")

    # Sample data
    sample_data = [
        {"name": "John", "age": 30, "city": "New York"},
        {"name": "Jane", "age": 25, "city": "London"},
        {"name": "Bob", "age": 35, "city": "Paris"}
    ]

    # Create HTML visualization
    html_table = pbi.create_simple_html_table(sample_data)
    print("HTML Table created:")
    print(html_table[:200] + "...")

    # Test visualization (will fail if credentials not configured)
    result = pbi.visualize_query_results(sample_data)
    print(f"\nVisualization Result: {result['message']}")


if __name__ == "__main__":
    test_powerbi()

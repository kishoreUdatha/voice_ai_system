"""
Training Dataset Generator for Query Builder Model
Generates diverse query examples for all database types
"""

import json
import random
from typing import Dict, Any, List, Tuple
from pathlib import Path
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from query_builder import DatabaseType


class QueryDatasetGenerator:
    """
    Generate training datasets for text-to-query model
    Supports SQL and NoSQL databases
    """

    def __init__(self, output_dir: str = "data/training_data"):
        """Initialize dataset generator"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Sample schemas
        self.sql_schemas = self._get_sql_schemas()
        self.nosql_schemas = self._get_nosql_schemas()

        # Query templates
        self.templates = self._get_query_templates()

    def _get_sql_schemas(self) -> Dict[str, Dict[str, List[str]]]:
        """Get sample SQL schemas"""
        return {
            'ecommerce': {
                'users': ['id', 'name', 'email', 'age', 'city', 'created_at'],
                'products': ['id', 'name', 'price', 'category', 'stock', 'rating'],
                'orders': ['id', 'user_id', 'product_id', 'quantity', 'total_price', 'status', 'order_date'],
                'reviews': ['id', 'user_id', 'product_id', 'rating', 'comment', 'created_at']
            },
            'hr_system': {
                'employees': ['id', 'name', 'email', 'department', 'salary', 'hire_date', 'manager_id'],
                'departments': ['id', 'name', 'budget', 'location'],
                'projects': ['id', 'name', 'department_id', 'budget', 'start_date', 'end_date'],
                'attendance': ['id', 'employee_id', 'date', 'check_in', 'check_out', 'hours']
            },
            'blog': {
                'authors': ['id', 'name', 'email', 'bio', 'joined_date'],
                'posts': ['id', 'author_id', 'title', 'content', 'views', 'published_date', 'status'],
                'comments': ['id', 'post_id', 'user_id', 'content', 'created_at'],
                'categories': ['id', 'name', 'description']
            }
        }

    def _get_nosql_schemas(self) -> Dict[str, Dict[str, List[str]]]:
        """Get sample NoSQL schemas (collections and fields)"""
        return {
            'social_media': {
                'users': ['_id', 'username', 'email', 'followers', 'following', 'bio', 'created_at'],
                'posts': ['_id', 'user_id', 'content', 'likes', 'shares', 'comments', 'timestamp'],
                'messages': ['_id', 'from_user', 'to_user', 'content', 'read', 'timestamp']
            },
            'iot_data': {
                'sensors': ['_id', 'sensor_id', 'location', 'type', 'last_reading', 'status'],
                'readings': ['_id', 'sensor_id', 'value', 'unit', 'timestamp', 'quality'],
                'alerts': ['_id', 'sensor_id', 'severity', 'message', 'acknowledged', 'timestamp']
            }
        }

    def _get_query_templates(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get query templates for different database types"""
        return {
            'sql_select': [
                {
                    'nl': "Show all {table}",
                    'sql': "SELECT * FROM {table};",
                    'difficulty': 'easy'
                },
                {
                    'nl': "Get {columns} from {table}",
                    'sql': "SELECT {columns} FROM {table};",
                    'difficulty': 'easy'
                },
                {
                    'nl': "Find {table} where {column} is greater than {value}",
                    'sql': "SELECT * FROM {table} WHERE {column} > {value};",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Show {table} where {column} equals {value}",
                    'sql': "SELECT * FROM {table} WHERE {column} = '{value}';",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Get {table} where {column} between {val1} and {val2}",
                    'sql': "SELECT * FROM {table} WHERE {column} BETWEEN {val1} AND {val2};",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Find top {limit} {table} ordered by {column} descending",
                    'sql': "SELECT * FROM {table} ORDER BY {column} DESC LIMIT {limit};",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Show {table} where {col1} > {val1} and {col2} < {val2}",
                    'sql': "SELECT * FROM {table} WHERE {col1} > {val1} AND {col2} < {val2};",
                    'difficulty': 'hard'
                }
            ],
            'sql_aggregate': [
                {
                    'nl': "Count all {table}",
                    'sql': "SELECT COUNT(*) as count FROM {table};",
                    'difficulty': 'easy'
                },
                {
                    'nl': "Average {column} of {table}",
                    'sql': "SELECT AVG({column}) as average FROM {table};",
                    'difficulty': 'easy'
                },
                {
                    'nl': "Sum of {column} in {table}",
                    'sql': "SELECT SUM({column}) as total FROM {table};",
                    'difficulty': 'easy'
                },
                {
                    'nl': "Maximum {column} from {table}",
                    'sql': "SELECT MAX({column}) as maximum FROM {table};",
                    'difficulty': 'easy'
                },
                {
                    'nl': "Minimum {column} from {table}",
                    'sql': "SELECT MIN({column}) as minimum FROM {table};",
                    'difficulty': 'easy'
                },
                {
                    'nl': "Count {table} grouped by {column}",
                    'sql': "SELECT {column}, COUNT(*) as count FROM {table} GROUP BY {column};",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Sum {col1} per {col2} in {table}",
                    'sql': "SELECT {col2}, SUM({col1}) as total FROM {table} GROUP BY {col2};",
                    'difficulty': 'medium'
                }
            ],
            'sql_join': [
                {
                    'nl': "Show {table1} with their {table2}",
                    'sql': "SELECT * FROM {table1} INNER JOIN {table2} ON {table1}.id = {table2}.{table1}_id;",
                    'difficulty': 'hard'
                },
                {
                    'nl': "Get all {table1} and their {table2}",
                    'sql': "SELECT * FROM {table1} LEFT JOIN {table2} ON {table1}.id = {table2}.{table1}_id;",
                    'difficulty': 'hard'
                }
            ],
            'mongodb_find': [
                {
                    'nl': "Show all {collection}",
                    'mongodb': "db.{collection}.find({{}})",
                    'difficulty': 'easy'
                },
                {
                    'nl': "Find {collection} where {field} equals {value}",
                    'mongodb': "db.{collection}.find({{\"{field}\": \"{value}\"}})",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Get {collection} where {field} is greater than {value}",
                    'mongodb': "db.{collection}.find({{\"{field}\": {{\"$gt\": {value}}}}})",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Find top {limit} {collection}",
                    'mongodb': "db.{collection}.find({{}}).limit({limit})",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Count all {collection}",
                    'mongodb': "db.{collection}.countDocuments({{}})",
                    'difficulty': 'easy'
                }
            ],
            'mongodb_aggregate': [
                {
                    'nl': "Average {field} of {collection}",
                    'mongodb': "db.{collection}.aggregate([{{\"$group\": {{\"_id\": null, \"average\": {{\"$avg\": \"${field}\"}}}}}}])",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Sum {field} in {collection}",
                    'mongodb': "db.{collection}.aggregate([{{\"$group\": {{\"_id\": null, \"total\": {{\"$sum\": \"${field}\"}}}}}}])",
                    'difficulty': 'medium'
                },
                {
                    'nl': "Count {collection} grouped by {field}",
                    'mongodb': "db.{collection}.aggregate([{{\"$group\": {{\"_id\": \"${field}\", \"count\": {{\"$sum\": 1}}}}}}])",
                    'difficulty': 'hard'
                }
            ]
        }

    def generate_sql_examples(self, database_type: str = 'mysql',
                             num_examples: int = 1000) -> List[Dict[str, str]]:
        """
        Generate SQL training examples

        Args:
            database_type: SQL database type (mysql, postgresql, sqlite)
            num_examples: Number of examples to generate

        Returns:
            List of {input, output, metadata} dictionaries
        """
        examples = []

        for schema_name, schema in self.sql_schemas.items():
            for _ in range(num_examples // len(self.sql_schemas)):
                # Select random template category
                category = random.choice(['sql_select', 'sql_aggregate', 'sql_join'])
                templates = self.templates[category]

                # Select random template
                template = random.choice(templates)

                # Fill template with schema data
                example = self._fill_sql_template(template, schema, schema_name)

                if example:
                    example['database_type'] = database_type
                    example['schema'] = schema_name
                    examples.append(example)

        return examples

    def generate_mongodb_examples(self, num_examples: int = 1000) -> List[Dict[str, str]]:
        """
        Generate MongoDB training examples

        Args:
            num_examples: Number of examples to generate

        Returns:
            List of {input, output, metadata} dictionaries
        """
        examples = []

        for schema_name, schema in self.nosql_schemas.items():
            for _ in range(num_examples // len(self.nosql_schemas)):
                # Select random template category
                category = random.choice(['mongodb_find', 'mongodb_aggregate'])
                templates = self.templates[category]

                # Select random template
                template = random.choice(templates)

                # Fill template with schema data
                example = self._fill_mongodb_template(template, schema, schema_name)

                if example:
                    example['database_type'] = 'mongodb'
                    example['schema'] = schema_name
                    examples.append(example)

        return examples

    def _fill_sql_template(self, template: Dict[str, Any],
                          schema: Dict[str, List[str]],
                          schema_name: str) -> Dict[str, str]:
        """Fill SQL template with actual schema data"""
        try:
            nl_template = template['nl']
            sql_template = template['sql']

            # Get random table
            table = random.choice(list(schema.keys()))
            columns = schema[table]

            # Get random columns
            column = random.choice(columns)
            col1 = random.choice(columns)
            col2 = random.choice([c for c in columns if c != col1]) if len(columns) > 1 else col1

            # Get random values
            value = self._get_random_value(column)
            val1 = random.randint(1, 100)
            val2 = random.randint(101, 200)
            limit = random.choice([5, 10, 20, 50])

            # For joins, get two tables
            tables = list(schema.keys())
            table1 = random.choice(tables)
            table2 = random.choice([t for t in tables if t != table1]) if len(tables) > 1 else table1

            # Format natural language
            nl_query = nl_template.format(
                table=table,
                table1=table1,
                table2=table2,
                columns=f"{column}, {col1}",
                column=column,
                col1=col1,
                col2=col2,
                value=value,
                val1=val1,
                val2=val2,
                limit=limit
            )

            # Format SQL query
            sql_query = sql_template.format(
                table=table,
                table1=table1,
                table2=table2,
                columns=f"{column}, {col1}",
                column=column,
                col1=col1,
                col2=col2,
                value=value,
                val1=val1,
                val2=val2,
                limit=limit
            )

            return {
                'input': nl_query,
                'output': sql_query,
                'difficulty': template['difficulty'],
                'category': 'sql'
            }

        except Exception as e:
            print(f"Error filling SQL template: {e}")
            return None

    def _fill_mongodb_template(self, template: Dict[str, Any],
                              schema: Dict[str, List[str]],
                              schema_name: str) -> Dict[str, str]:
        """Fill MongoDB template with actual schema data"""
        try:
            nl_template = template['nl']
            mongodb_template = template['mongodb']

            # Get random collection
            collection = random.choice(list(schema.keys()))
            fields = schema[collection]

            # Get random field
            field = random.choice(fields)

            # Get random value
            value = self._get_random_value(field)
            limit = random.choice([5, 10, 20])

            # Format natural language
            nl_query = nl_template.format(
                collection=collection,
                field=field,
                value=value,
                limit=limit
            )

            # Format MongoDB query
            mongodb_query = mongodb_template.format(
                collection=collection,
                field=field,
                value=value,
                limit=limit
            )

            return {
                'input': nl_query,
                'output': mongodb_query,
                'difficulty': template['difficulty'],
                'category': 'mongodb'
            }

        except Exception as e:
            print(f"Error filling MongoDB template: {e}")
            return None

    def _get_random_value(self, field_name: str) -> Any:
        """Generate random value based on field name"""
        if 'id' in field_name.lower():
            return random.randint(1, 1000)
        elif 'name' in field_name.lower() or 'title' in field_name.lower():
            return random.choice(['John', 'Alice', 'Bob', 'Product', 'Item'])
        elif 'email' in field_name.lower():
            return f"user{random.randint(1, 100)}@example.com"
        elif 'price' in field_name.lower() or 'salary' in field_name.lower():
            return random.randint(100, 10000)
        elif 'age' in field_name.lower():
            return random.randint(18, 65)
        elif 'status' in field_name.lower():
            return random.choice(['active', 'pending', 'completed', 'cancelled'])
        else:
            return random.randint(1, 100)

    def save_dataset(self, examples: List[Dict[str, str]], filename: str):
        """Save dataset to JSON file"""
        filepath = self.output_dir / filename

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(examples, f, indent=2, ensure_ascii=False)

        print(f"Saved {len(examples)} examples to {filepath}")

    def generate_full_dataset(self, sql_examples: int = 5000,
                            mongodb_examples: int = 2000) -> Dict[str, List]:
        """
        Generate complete dataset for all database types

        Args:
            sql_examples: Number of SQL examples
            mongodb_examples: Number of MongoDB examples

        Returns:
            Dictionary with all examples
        """
        print("[Dataset Generator] Generating training dataset...")

        dataset = {
            'sql': [],
            'mongodb': [],
            'all': []
        }

        # Generate SQL examples
        print(f"Generating {sql_examples} SQL examples...")
        sql_data = self.generate_sql_examples(num_examples=sql_examples)
        dataset['sql'] = sql_data
        dataset['all'].extend(sql_data)

        # Generate MongoDB examples
        print(f"Generating {mongodb_examples} MongoDB examples...")
        mongo_data = self.generate_mongodb_examples(num_examples=mongodb_examples)
        dataset['mongodb'] = mongo_data
        dataset['all'].extend(mongo_data)

        # Shuffle combined dataset
        random.shuffle(dataset['all'])

        # Split into train/val/test
        total = len(dataset['all'])
        train_size = int(0.8 * total)
        val_size = int(0.1 * total)

        dataset['train'] = dataset['all'][:train_size]
        dataset['val'] = dataset['all'][train_size:train_size + val_size]
        dataset['test'] = dataset['all'][train_size + val_size:]

        print(f"\n[Dataset Statistics]")
        print(f"  Total examples: {total}")
        print(f"  Train: {len(dataset['train'])}")
        print(f"  Validation: {len(dataset['val'])}")
        print(f"  Test: {len(dataset['test'])}")
        print(f"  SQL examples: {len(dataset['sql'])}")
        print(f"  MongoDB examples: {len(dataset['mongodb'])}")

        # Save datasets
        self.save_dataset(dataset['train'], 'train.json')
        self.save_dataset(dataset['val'], 'val.json')
        self.save_dataset(dataset['test'], 'test.json')
        self.save_dataset(dataset['sql'], 'sql_only.json')
        self.save_dataset(dataset['mongodb'], 'mongodb_only.json')

        return dataset


if __name__ == "__main__":
    # Generate dataset
    generator = QueryDatasetGenerator()
    dataset = generator.generate_full_dataset(sql_examples=5000, mongodb_examples=2000)

    print("\n[Dataset Generation Complete]")
    print(f"Files saved to: {generator.output_dir}")

import boto3
import logging
import os
from botocore.exceptions import ClientError
from botocore.config import Config
import concurrent.futures
from collections import defaultdict
from functools import partial
import json
import csv

"""Environment Variables:
LOG_LEVEL
MAX_THREADS
INCLUDE_ACCOUNTS
EXCLUDE_ACCOUNTS
"""

config = Config(retries={"max_attempts": 10, "mode": "standard"})

session = boto3.Session()


org_client = boto3.client("organizations", config=config)


log_level = os.environ.get("LOG_LEVEL", "WARNING").upper()
logger = logging.getLogger()
logger.setLevel(log_level)

max_threads = int(os.environ.get("MAX_THREADS", "3"))

if "INCLUDE_ACCOUNTS" in os.environ:
    include_accounts = json.loads(os.environ["INCLUDE_ACCOUNTS"])

if "EXCLUDE_ACCOUNTS" in os.environ:
    exclude_accounts = json.loads(os.environ["EXCLUDE_ACCOUNTS"])


def map_ou_account(ou_dict, account):
    logger.info("Inside function map_ou_account")
    response = org_client.list_parents(ChildId=account["Id"])
    for parent in response["Parents"]:
        if parent["Type"] == "ORGANIZATIONAL_UNIT":
            ou_response = org_client.describe_organizational_unit(
                OrganizationalUnitId=parent["Id"]
            )
            ou_name = ou_response["OrganizationalUnit"]["Name"].lower()
            ou_dict[ou_name].add(account["Id"])


def populate_ou_dict() -> dict:
    logger.info("Inside function populate_ou_dict")
    # ou_dict = initialize_ou_dict()
    ou_dict = defaultdict(set)
    paginator = org_client.get_paginator("list_accounts")
    page_iterator = paginator.paginate()

    for page in page_iterator:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_threads) as executor:
            worker = partial(map_ou_account, ou_dict)
            executor.map(worker, page["Accounts"])
    # Add accounts
    ou_dict["aws2"] = ou_dict.get("dev") | ou_dict.get("qa") | ou_dict.get("prod")
    if (
        ou_dict.get("sandbox") is not None
        and ou_dict.get("non-production") is not None
        and ou_dict.get("production") is not None
        and ou_dict.get("shared services") is not None
    ):
        ou_dict["aws1"] = (
            ou_dict.get("sandbox"),
            ou_dict.get("non-production"),
            ou_dict.get("production"),
            ou_dict.get("shared services"),
        )
    return ou_dict


def retrieve_instance_recommendations(recommendations_list: list, account_id: list):
    for region in ["us-east-1", "us-east-2"]:
        retrieve_ec2_instance_recommendations(recommendations_list, account_id, region)
        retrieve_rds_database_recommendations(recommendations_list, account_id, region)


def retrieve_rds_database_recommendations(
    recommendations_list: list, account_id: list, region: str = "us-east-2"
):

    try:

        compute_optimizer_client = session.client(
            "compute-optimizer", region_name=region, config=config, verify=False
        )
        response = compute_optimizer_client.get_rds_database_recommendations(
            accountIds=[account_id],
            filters=[{"name": "InstanceFinding", "values": ["Overprovisioned"]}],
        )
        # operation_parameters = {"Bucket": "my-bucket", "Prefix": "foo/baz"}
        recommendations_list.extend(
            populate_instance_recommendations(
                "RDS",
                region,
                response,
                "rdsDBRecommendations",
                "instanceRecommendationOptions",
                "resourceArn",
                "currentDBInstanceClass",
                "dbInstanceClass",
            )
        )
        while "NextToken" in response:
            response = compute_optimizer_client.get_ec2_instance_recommendations(
                accountIds=[account_id],
                filters=[{"Name": "InstanceFinding", "Values": ["Overprovisioned"]}],
                NextToken=response["NextToken"],
            )
            recommendations_list.append(
                populate_instance_recommendations(
                    "RDS",
                    region,
                    response,
                    "instanceRecommendationOptions",
                    "resourceArn",
                )
            )
        logger.info(recommendations_list)

    except Exception as e:
        print(f"Error retrieving RDS instance recommendations: {e}")
        return


def retrieve_ec2_instance_recommendations(
    recommendations_list: list, account_id: list, region: str = "us-east-2"
):
    try:

        compute_optimizer_client = session.client(
            "compute-optimizer", region_name=region, config=config, verify=False
        )
        response = compute_optimizer_client.get_ec2_instance_recommendations(
            accountIds=[account_id],
            filters=[{"name": "Finding", "values": ["Overprovisioned"]}],
        )

        recommendations_list.extend(
            populate_instance_recommendations(
                "EC2", region, response, "instanceRecommendations"
            )
        )
        while "NextToken" in response:
            response = compute_optimizer_client.get_ec2_instance_recommendations(
                accountIds=[account_id],
                filters=[{"Name": "Finding", "Values": ["Overprovisioned"]}],
                NextToken=response["NextToken"],
            )
            recommendations_list.append(
                populate_instance_recommendations(
                    "EC2", region, response, "instanceRecommendations"
                )
            )
        logger.info(recommendations_list)

    except Exception as e:
        logger.error(f"Error retrieving EC2 instance recommendations: {e}")
        return


def populate_instance_recommendations(
    service: str,
    region: str,
    response,
    recommendation_key: str = "instanceRecommendations",
    recommendation_options_key: str = "recommendationOptions",
    instance_type_key: str = "instanceArn",
    current_type_key: str = "currentInstanceType",
    recommendation_type_key: str = "instanceType",
):
    recommendations_list = list()
    for recommendation in response[recommendation_key]:
        recommendations_list.append(
            ComputeOptimizer(
                service,
                recommendation["accountId"],
                region,
                recommendation[instance_type_key],
                recommendation[recommendation_options_key][0]["savingsOpportunity"][
                    "estimatedMonthlySavings"
                ],
                recommendation[recommendation_options_key][0][
                    "savingsOpportunityAfterDiscounts"
                ]["estimatedMonthlySavings"],
                recommendation[current_type_key],
                recommendation[recommendation_options_key][0][recommendation_type_key],
            )
        )
    return recommendations_list


def lambda_handler(event, context):
    account_list = list()
    if include_accounts:
        account_list = set(include_accounts)
    else:
        ou_dict = populate_ou_dict()
        account_list = (
            ou_dict["prod"] | ou_dict["production"] | ou_dict["shared services"]
        )
        # account_list = ou_dict["dev"] | ou_dict["sandbox"]
        # account_list = ou_dict["qa"] | ou_dict["non-production"]
    if exclude_accounts:
        account_list -= exclude_accounts
    recommendations_list = list()

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_threads) as executor:
        worker = partial(retrieve_instance_recommendations, recommendations_list)
        executor.map(worker, account_list)
    write_to_file("/tmp/a.csv", recommendations_list)


def write_to_file(file_name: str, recommendation_list: list):
    with open(file_name, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "Service",
                "Account",
                "region",
                "Instance",
                "Regular Savings",
                "Discounted Savings",
                "Current",
                "Recommended",
            ]
        )
        for recommendation in recommendation_list:
            writer.writerow(
                [
                    recommendation.service,
                    recommendation.account_id,
                    recommendation.region,
                    recommendation.instance_id,
                    recommendation.regular_savings,
                    recommendation.discount_savings,
                    recommendation.current_type,
                    recommendation.recommended_type,
                ]
            )

    file.close()


class ComputeOptimizer:
    def __init__(
        self,
        service,
        account_id,
        region,
        instance_id,
        regular_savings,
        discount_savings,
        current_type,
        recommended_type,
    ):
        self.service = service
        self.account_id = account_id
        self.region = region
        self.instance_id = instance_id
        self.regular_savings = regular_savings["value"]
        self.discount_savings = discount_savings["value"]
        self.current_type = current_type
        self.recommended_type = recommended_type

    def __str__(self):
        return "service:{}, account_id: {},region{}, instance_id: {}, regular_savings: {},discount_savings: {}, current_type: {}, recommended_type: {}".format(
            self.service,
            self.account_id,
            self.region,
            self.instance_id,
            self.regular_savings,
            self.discount_savings,
            self.current_type,
            self.recommended_type,
        )

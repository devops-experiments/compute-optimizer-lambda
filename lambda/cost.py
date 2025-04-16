import boto3
import logging
import os
from botocore.exceptions import ClientError
from botocore.config import Config
import concurrent.futures
from collections import defaultdict
from functools import partial
import json

"""Environment Variables:
LOG_LEVEL
MAX_THREADS
INCLUDE_ACCOUNTS
EXCLUDE_ACCOUNTS
"""

config = Config(retries={"max_attempts": 10, "mode": "standard"})

session = boto3.Session()
compute_optimizer_client = session.client("compute-optimizer")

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
            ou_dict.get("sandbox")
            | ou_dict.get("non-production")
            | ou_dict.get("production")
            | ou_dict.get("shared services")
        )
    return ou_dict


def retrieve_ec2_instance_recommendations(recommendations_list: list, account_id: list):
    try:

        response = compute_optimizer_client.get_ec2_instance_recommendations(
            accountIds=[account_id],
            filters=[{"name": "Finding", "values": ["Overprovisioned"]}],
        )
        # operation_parameters = {"Bucket": "my-bucket", "Prefix": "foo/baz"}
        recommendations_list.append(populate_recommendations(response))
        while "NextToken" in response:
            print(recommendations_list)
            response = compute_optimizer_client.get_ec2_instance_recommendations(
                accountIds=[account_id],
                filters=[{"Name": "Finding", "Values": ["Overprovisioned"]}],
                NextToken=response["NextToken"],
            )
            recommendations_list.append(populate_recommendations(response))
        print(*recommendations_list)

    except Exception as e:
        print(f"Error retrieving EC2 instance recommendations: {e}")

        return []


def populate_recommendations(response):
    for recommendation in response["instanceRecommendations"]:
        return ComputeOptimizer(
            recommendation["accountId"],
            recommendation["instanceArn"],
            recommendation["recommendationOptions"][0]["savingsOpportunity"][
                "estimatedMonthlySavings"
            ],
            recommendation["recommendationOptions"][0][
                "savingsOpportunityAfterDiscounts"
            ]["estimatedMonthlySavings"],
            recommendation["currentInstanceType"],
            recommendation["recommendationOptions"][0]["instanceType"],
        )


# Retrieve EBS volume recommendations
def retrieve_ebs_volume_recommendations():
    try:
        response = compute_optimizer_client.get_ebs_volume_recommendations()

        if "volumeRecommendations" in response:
            recommendations = response["volumeRecommendations"]
            return recommendations

        return []

    except Exception as e:
        print(f"Error retrieving EBS volume recommendations: {e}")
        return []


def lambda_handler(event, context):
    account_list = list()
    if include_accounts:
        account_list = set(include_accounts)
    else:
        ou_dict = populate_ou_dict()
        account_list = ou_dict["dev"] + ou_dict["sandbox"]

    if exclude_accounts:
        account_list -= exclude_accounts
    recommendations_list = list()

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_threads) as executor:
        worker = partial(retrieve_ec2_instance_recommendations, recommendations_list)
        executor.map(worker, account_list)


class ComputeOptimizer:
    def __init__(
        self,
        account_id,
        instance_id,
        regular_savings,
        discount_savings,
        current_type,
        recommended_type,
    ):
        self.account_id = account_id
        self.instance_id = instance_id
        self.regular_savings = regular_savings
        self.discount_savings = discount_savings
        self.current_type = current_type
        self.recommended_type = recommended_type

    def __str__(self):
        return "account_id: {},instance_id: {}, regular_savings: {},discount_savings: {}, current_type: {}, recommended_type: {}".format(
            self.account_id,
            self.instance_id,
            self.regular_savings,
            self.discount_savings,
            self.current_type,
            self.recommended_type,
        )

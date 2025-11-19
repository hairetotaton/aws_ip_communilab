#!/usr/bin/env python3
"""Helper utilities for triggering remote sync via AWS SSM."""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from typing import Sequence

import boto3
from botocore.exceptions import BotoCoreError, ClientError


@dataclass
class SsmCommandResult:
    command_id: str
    status: str
    instance_id: str
    response: dict


def trigger_ssm_sync(
    instance_id: str,
    command: str,
    *,
    document_name: str = "AWS-RunShellScript",
    comment: str | None = None,
    region: str | None = None,
    working_directory: str | None = None,
    execution_timeout: int | None = None,
    wait: bool = False,
    wait_timeout: float = 600.0,
    poll_interval: float = 5.0,
) -> SsmCommandResult:
    """Send a shell command to the given instance via SSM."""

    if not instance_id:
        raise ValueError("instance_id is required for SSM sync")
    if not command:
        raise ValueError("command is required for SSM sync")

    client = boto3.client("ssm", region_name=region) if region else boto3.client("ssm")
    parameters = {"commands": [command]}
    if working_directory:
        parameters["workingDirectory"] = [working_directory]
    if execution_timeout:
        parameters["executionTimeout"] = [str(execution_timeout)]

    print(f"[SSM] Sending command to {instance_id}: {command}")
    response = client.send_command(
        InstanceIds=[instance_id],
        DocumentName=document_name,
        Parameters=parameters,
        Comment=comment or "",
    )
    command_id = response["Command"]["CommandId"]
    status = response["Command"]["Status"]
    result = SsmCommandResult(
        command_id=command_id,
        status=status or "Pending",
        instance_id=instance_id,
        response=response,
    )

    if not wait:
        return result

    start = time.time()
    final_status = status or "Pending"
    while True:
        time.sleep(poll_interval)
        invocation = client.get_command_invocation(
            CommandId=command_id,
            InstanceId=instance_id,
        )
        final_status = invocation.get("Status", final_status)
        print(f"[SSM] Command {command_id} status: {final_status}")
        if final_status in {"Success", "Cancelled", "Failed", "TimedOut", "Cancelling"}:
            result.status = final_status
            result.response["Invocation"] = invocation
            break
        if (time.time() - start) > wait_timeout:
            print(f"[SSM] Wait timeout reached for command {command_id}")
            break

    return result


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Trigger remote sync via AWS SSM")
    parser.add_argument("--instance-id", required=True)
    parser.add_argument(
        "--command",
        required=True,
        help="Shell command to execute on the remote instance.",
    )
    parser.add_argument("--document-name", default="AWS-RunShellScript")
    parser.add_argument("--comment", default="CommuniLab artifact sync")
    parser.add_argument("--region", default=None)
    parser.add_argument("--working-directory", default=None)
    parser.add_argument("--execution-timeout", type=int, default=None)
    parser.add_argument("--wait", action="store_true")
    parser.add_argument("--wait-timeout", type=float, default=600.0)
    parser.add_argument("--poll-interval", type=float, default=5.0)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        result = trigger_ssm_sync(
            instance_id=args.instance_id,
            command=args.command,
            document_name=args.document_name,
            comment=args.comment,
            region=args.region,
            working_directory=args.working_directory,
            execution_timeout=args.execution_timeout,
            wait=args.wait,
            wait_timeout=args.wait_timeout,
            poll_interval=args.poll_interval,
        )
    except (BotoCoreError, ClientError, ValueError) as exc:
        raise SystemExit(f"Failed to trigger SSM sync: {exc}") from exc

    print(
        json.dumps(
            {
                "commandId": result.command_id,
                "instanceId": result.instance_id,
                "status": result.status,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()

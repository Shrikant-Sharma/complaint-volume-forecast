"""Run the weekly job once on a small EC2 instance, read its output, and confirm nothing is left.

    python aws/run_once_on_ec2.py --repo https://github.com/<you>/complaint-volume-forecast --dry-run
    python aws/run_once_on_ec2.py --repo https://github.com/<you>/complaint-volume-forecast

The instance clones the public repository, runs 05_weekly_run.py, prints results/latest.md to its
console log and powers off. It is launched to terminate on shutdown, and this script terminates it
anyway after 20 minutes. It needs no key pair, no open port and no role. The run on the instance
changes nothing in the repository: the scheduled run on GitHub is the one that keeps the log.

Credentials come from the environment (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION),
set in the PowerShell window with $env: and nowhere else. It ran once against AWS on November 28, 2026.
"""
import argparse
import os
import time

AMI_PARAMETER = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
TAG = {"Key": "project", "Value": "complaint-volume-forecast"}
HERE = os.path.dirname(os.path.abspath(__file__))


def user_data(repo):
    with open(os.path.join(HERE, "user_data.sh"), encoding="utf-8") as f:
        return f.read().replace("__REPO_URL__", repo)


def tagged_instances(ec2):
    found = ec2.describe_instances(Filters=[
        {"Name": "tag:project", "Values": [TAG["Value"]]},
        {"Name": "instance-state-name", "Values": ["pending", "running", "stopping", "stopped", "shutting-down"]}])
    return [i["InstanceId"] for r in found["Reservations"] for i in r["Instances"]]


def main(ec2=None, ssm=None, wait=time.sleep):
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--instance-type", default="t3.small")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    script = user_data(args.repo)
    if args.dry_run:
        print(f"would launch one {args.instance_type} from {AMI_PARAMETER}, terminate on shutdown, with this script:\n")
        print(script)
        return None
    if ec2 is None:
        import boto3
        ec2, ssm = boto3.client("ec2"), boto3.client("ssm")
    ami = ssm.get_parameter(Name=AMI_PARAMETER)["Parameter"]["Value"]
    started = ec2.run_instances(
        ImageId=ami, InstanceType=args.instance_type, MinCount=1, MaxCount=1, UserData=script,
        InstanceInitiatedShutdownBehavior="terminate",
        TagSpecifications=[{"ResourceType": "instance", "Tags": [TAG]}])
    instance = started["Instances"][0]["InstanceId"]
    print("launched", instance, "from", ami)
    output, state = "", "pending"
    try:
        for _ in range(80):                                    # up to 20 minutes
            wait(15)
            state = ec2.describe_instances(InstanceIds=[instance])["Reservations"][0]["Instances"][0]["State"]["Name"]
            output = ec2.get_console_output(InstanceId=instance, Latest=True).get("Output", "") or output
            if state in ("shutting-down", "terminated") or "=== WEEKLY RUN END ===" in output or "RUN FAILED" in output:
                break
    finally:
        ec2.terminate_instances(InstanceIds=[instance])
        print("terminate requested for", instance)
    if "=== LATEST ===" in output:
        print(output.split("=== LATEST ===")[1].split("=== WEEKLY RUN END ===")[0])
    else:
        print("The console log did not show the result. Last lines:\n", output[-2000:])
    for _ in range(40):
        left = tagged_instances(ec2)
        if not left:
            break
        wait(15)
    print("instances still alive with this project's tag:", left or "none")
    return {"instance": instance, "ok": "=== WEEKLY RUN END ===" in output, "left": left}


if __name__ == "__main__":
    main()

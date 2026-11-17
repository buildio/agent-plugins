# AWS → Build

Source: [Build's AWS migration guide](https://docs.build.io/migrate/aws/). Existing application containers often move unchanged; surrounding infrastructure is the main migration scope. The mapping approach also applies to GCP/Azure, but their service-specific settings need separate discovery.

Read Dockerfiles, ECS service/task definitions, EC2 startup scripts, IaC, timers/EventBridge, ALB health checks, security groups, VPC routes, CloudWatch, RDS/ElastiCache, Parameter Store/Secrets Manager references and application SDK calls. Classify every dependency as replaced, retained, or unresolved.

| AWS | Build |
| --- | --- |
| EC2 / ECS web or consumer process | Web / worker dynos |
| EventBridge or instance timer | Scheduled app command |
| RDS / ElastiCache | Compatible managed add-ons; data transfer separate |
| VPC / load balancer / Route 53 | Platform networking, private by default; verify public ingress and DNS separately |
| IAM platform access | Account-level role-based access |
| CloudWatch | Built-in metrics, logs and activity; verify required retention/export |
| CodePipeline / CodeDeploy | Pipelines, review apps, rollback |

Build platform roles do not grant access to retained AWS resources. IAM policies and ECS task-role credential injection do not migrate. For S3/SQS/SES and other specialist services, explicitly retain AWS with supported least-privilege credential delivery or replace with a chosen third-party service. Do not assume Build has an equivalent for every AWS API.

Create/select the app and connect its Dockerfile repository; a buildpack is an option for CI-built source. Map application process commands into a Procfile and configure schedules. For Dockerfile deployments, the Procfile is only a command catalog: Build derives web from `CMD`; extra processes must actually be registered through supported controls or separate apps. Verify the running formation before claiming workers or schedules migrated. ECS task command overrides must be preserved in worker/one-shot commands rather than relying on the Docker default web command. Separate services where their lifecycle/network boundary requires it. Move env/config securely from Parameter Store/Secrets Manager; preserve stage boundaries and rotation expectations.

Deploy web first. Verify health paths, logs, private reachability, service-to-service auth, public exposure and rules formerly enforced by security groups. Check retained AWS calls from the target runtime, without enabling production side effects during validation.

Use [data migration](data.md) for reachable RDS imports into Schema To Go. Confirm reachability using an appropriately scoped supported connection path; do not open the database broadly to make import succeed. Large production transfers generally need replication planning. Verify business records, object keys, queue ownership and relationships, not just row counts.

Cut over DNS after parity; keep source infrastructure until confidence and data rollback are established. Decommission only within explicit scope.

Acceptance examples: an order retains its customer/line-item relationships, one consumer transitions it once, its receipt object remains readable through the retained object-store integration, readiness fails with an unreachable database, and logs/health/network behavior match the intended service boundary.

# Infrastructure retirement runbook

**Status: proposed; not executed.** This document is a review and verification
checklist, not an executable destroy plan. The repository is an archive of
historical articles. Retiring the hosted site must not delete historical
content, public downloadable assets, source control, the domain registration,
mail, or unrelated AWS resources. No cloud resource deletion, state change,
DNS edit, paid spend or account closure is authorized merely by merging this
document.

## 1. Freeze external deployment before opening or merging the retirement PR

Repository evidence, not verified current cloud state:

| Source | Legacy trigger / dependency |
| --- | --- |
| `.github/workflows/ci.yml` | Every push and pull request runs a Docker build and registry login; pushes to `main` or `develop` publish respective image tags. No path restriction. This PR removes the workflow, not past jobs or external hooks. |
| `terraform/main.tf` | Amplify app branch auto-build enabled; `main` and `develop` pull-request previews enabled; webhook per branch; auto branch deletion configured. A PR itself may start a hosted build or publish a temporary public URL. |
| Terraform Cloud configuration in `terraform/main.tf` | Remote workspace; VCS-triggered plans, speculative PR plans and auto-apply may exist independently of repository CI. |
| `amplify/backend/backend-config.json` | Separate Amplify CLI Gen 1 contact backend with hosting, AppSync and Lambda dependencies; actual deployed environments are unverified. |

Before any push/PR, confirm the correct personal account, app, region(s), and
workspace using authorized read-only access. Identify GitHub Apps/webhooks,
Amplify automatic builds/PR previews, pending builds, and Terraform Cloud VCS
connections/auto-apply in the actual control planes. The tracked configuration
is not proof of live state. Disable only the exact legacy deployment triggers
in a separate, approved operator change and verify read-back. Do not disable
generic GitHub organization integrations, mail, or unrelated repositories.
Confirm there is no permitted automatic deployment path, including existing
branch-specific workflow definitions and external preview providers. A draft
PR, a docs-only diff, or removal of a workflow from the proposed branch is not
proof of safety. Do not trigger new hosted jobs to test this.

## 2. Inventory, archive and dependency gates

Before any service changes, privately record the exact account/region, logical
resource IDs, ownership, actual billing, resource tags, dependency links and
current export/rollback procedures. Use read-only tools; retain sensitive
outputs outside this public repository. Do not print contact data, tokens,
Terraform state, secret values or private resource identifiers in PRs.

- Compare the actual site and its public URLs against the preserved articles,
  code examples, images and downloads at the intended replacement. Verify
  canonical attribution, URL mapping, historical dates and content accessibility.
  Record redirect/retention decisions for every legacy URL before removing
  hosting. Do not assume a platform import preserved all assets.
- Verify backups of source, static media and any intentionally retained exported
  site. Keep the immutable source commit and submodule revision, and validate
  restoration offline. Do not erase source history or intentionally retained
  public lab assets.
- Inventory Amplify apps, branches, preview environments, webhooks, custom
  domains, hosting and underlying service dependencies; do not infer live
  resources from template files alone.
- Identify actual Terraform Cloud workspace, attached VCS configuration,
  state lineage/version, run history and managed objects. Export any necessary
  state securely to an approved private location; state can contain credentials.
  No state removal, workspace deletion, refresh, apply or destroy during
  inventory. A remote-state backend is not itself proof of resource ownership.
- Contact stack: inventory AppSync API and API keys, DynamoDB tables/streams,
  Lambda contact uploader, event source mappings, SES send identity and any
  other consumers, Amplify deployment buckets, CloudFormation stacks,
  generated roles and logs. Contact submissions may contain personal data;
  inventory configuration/counts only and agree private retention/export or
  deletion separately. Never export records to this repository.
- DNS/certificates: inventory Route 53 hosted zones, registrar renewal,
  nameservers, A/AAAA/CNAME/alias/redirect targets, MX, TXT/SPF/DKIM/DMARC and
  other records, ACM certificate associations, and any managed CloudFront
  distribution if present. Confirm shared consumers and email ownership.
  Preserve registration, email DNS and unrelated records. An Amplify-managed
  distribution may not be directly owned or safe to modify independently.
- Review charges and retention obligations in actual account. Capture baseline
  and expected savings, including retained domain/zone, logs or backups.

**Go/no-go:** owner approves the exact inventory, retained content and redirect
strategy, data handling, rollback and expected cost/impact; source exports
verify; all shared dependencies excluded. Missing authentication, unknown
ownership or unverified backups block retirement. No irreversible action from
this checklist alone.

## 3. Deliberate Terraform destroy (not a CI job)

The repository has **Terraform** for hosting and DNS and **Amplify CLI Gen 1**
for the separate contact backend. No CDK application, CDK stack entry point,
or CDK state is tracked; do not invent a CDK stack or run `cdk destroy`.
The Terraform state must establish which assets actually exist.

The retirement scopes are:

| Scope | Exact existing Terraform addresses (if in verified state) |
| --- | --- |
| Hosting | `aws_amplify_app.dev-knot-app`, `aws_amplify_branch.main`, `aws_amplify_branch.develop`, `aws_amplify_webhook.main`, `aws_amplify_webhook.DEVELOPMENT`, `aws_amplify_domain_association.dev-knot`. |
| Full | Hosting plus `aws_acm_certificate.blog`, `aws_acm_certificate.https-blog`, `aws_acm_certificate_validation.blog_cert`, verified `aws_route53_record.blog_cert[...]` instances and `aws_route53_zone.primary`. Full scope requires separate DNS/mail/URL approval; registration is not Terraform-managed here and is excluded. |

Choose full destruction only after mail and all retained DNS services are
safely migrated or proven unnecessary, with owner-approved URL impact. If
the zone still hosts mail or unrelated records, start with hosting only.
Do not delete a zone merely because the website is retired. Treat the
two public site certificates and validation records as retained until
verified safe to remove; they are not arbitrary cleanup targets.

### Prepare the exact reviewed plan

After all preceding approval gates, use an isolated checkout of the reviewed
configuration. In HCP Terraform, verify the *existing* organization
`dev-knot` and workspace `dev-knot-blog`, exact workspace ID, state
lineage/version, execution mode, provider account/role and region, VCS/auto-apply
disabled and no queued run. Do not initialize against a name that might create
a new workspace. The old Docker Terraform version 1.3.5 and local CLI 1.4.x
do not support HCP remote saved plans. The documented saved-plan path requires
a compatible CLI and workspace Terraform version of at least 1.6, and an
unlinked CLI-driven workspace. A VCS-linked workspace must use a separately
approved HCP UI/API destroy-run workflow (with the identical actual plan
review before apply); do not switch backend or unlink VCS as a shortcut.
Do not grant admin permissions merely to retrieve JSON; if the required
verified plan is unavailable, stop. See
[HCP CLI remote runs](https://developer.hashicorp.com/terraform/cloud-docs/workspaces/run/cli).

The following is an operator procedure, never an automated merge action.
Run from the repository root after an existing correctly initialized workspace
and owner-approved read-only state/plan access. Clear or inspect any
`TF_CLI_ARGS*` and workspace override settings before proceeding. Never store
actual account IDs, state backups or plan artifacts in this repository.
Keep plan files outside the checkout in an approved private location.

```bash
# Set VERIFIED_ACCOUNT to the independently verified personal AWS account ID
# in the operator's shell. Do not guess it or commit it.
: "${VERIFIED_ACCOUNT:?Verified account ID required}"
umask 077
ARTIFACT_DIR="$(mktemp -d)"
terraform -chdir=terraform workspace show  # compare with existing HCP workspace
terraform -chdir=terraform state list > "$ARTIFACT_DIR/state-addresses.txt"
# Securely back up verified state, if separately approved, outside the repo.
```

The provider account guard in `terraform/main.tf` allows only the supplied
account during retirement. Use workspace credentials when running remotely;
local STS identity alone does not prove remote provider identity.

For **hosting only**, targeting is an exceptional staged-retirement measure;
Terraform may expand dependencies. Inspect the actual deletion set, and stop
if the plan includes any retained or unexpected resource:

```bash
terraform -chdir=terraform plan -destroy \
  -var="retirement_expected_account_id=$VERIFIED_ACCOUNT" \
  -target=aws_amplify_app.dev-knot-app \
  -target=aws_amplify_branch.main \
  -target=aws_amplify_branch.develop \
  -target=aws_amplify_webhook.main \
  -target=aws_amplify_webhook.DEVELOPMENT \
  -target=aws_amplify_domain_association.dev-knot \
  -out="$ARTIFACT_DIR/retirement.tfplan"
terraform -chdir=terraform show "$ARTIFACT_DIR/retirement.tfplan"
terraform -chdir=terraform show -json "$ARTIFACT_DIR/retirement.tfplan" > "$ARTIFACT_DIR/plan.json"
python3 terraform/validate_retirement_plan.py \
  --plan-json "$ARTIFACT_DIR/plan.json" \
  --state-addresses "$ARTIFACT_DIR/state-addresses.txt" \
  --expected-account-id "$VERIFIED_ACCOUNT" --scope hosting
```

For **full** scope, repeat a fresh state inventory, plan and review after
explicit DNS/mail/URL approval. No targets are used; the validator requires
the exact complete state deletion set, with no create/update/replacement.

```bash
terraform -chdir=terraform plan -destroy \
  -var="retirement_expected_account_id=$VERIFIED_ACCOUNT" \
  -out="$ARTIFACT_DIR/retirement.tfplan"
terraform -chdir=terraform show "$ARTIFACT_DIR/retirement.tfplan"
terraform -chdir=terraform show -json "$ARTIFACT_DIR/retirement.tfplan" > "$ARTIFACT_DIR/plan.json"
python3 terraform/validate_retirement_plan.py \
  --plan-json "$ARTIFACT_DIR/plan.json" \
  --state-addresses "$ARTIFACT_DIR/state-addresses.txt" \
  --expected-account-id "$VERIFIED_ACCOUNT" --scope full --dns-approved
```

The validator is an offline safeguard, not authorization and not proof of
the live inventory. Review the actual plan and record hashes of the plan
reference/binary, JSON and state-address list privately. If the state,
workspace, provider identity, run ID, plan contents or dependencies change,
discard the plan and repeat. HCP remote saved plans may become stale.

**Separate exact approval required immediately before apply.** Only the
operator, after verifying the approved plan artifact/hashes and workspace
again, may deliberately apply that *same* supported saved plan:

```bash
# This command permanently destroys the approved resources.
# Run only after exact state, plan review and separate action-time approval.
terraform -chdir=terraform apply "$ARTIFACT_DIR/retirement.tfplan"
```

A saved-plan apply does not ask for a new confirmation. Never add
`-auto-approve`, a blind `terraform destroy`, an apply job or GitHub trigger.
Do not run a normal apply after successful partial/full retirement: it would
recreate the still-declared historical resources. Keep deployment connections
disabled and the workspace retained until post-destroy state/readback and
archive decisions are verified. The original IaC remains for audit.

### Contact backend (separate owner-approved operation)

The tracked Gen 1 Amplify project includes the generated CloudFormation
backend and contact pipeline. It is not a CDK project and the Terraform host
state cannot prove ownership of its resources. Under Section 2 gates,
verify exact AWS account, deployed app/environment, nested stack IDs, data
retention, SES consumers and rollback. Use a disposable checkout; inspect
`amplify env list`, exact environment metadata and status with the existing
authorized Gen 1 CLI, without creating environments or deploying.

The documented Gen 1 `amplify env remove <verified-environment>` removes that
environment and its cloud resources; `amplify delete` affects the entire
project. Neither is a safe blanket command. After reviewing the exact
environment's resources and acquiring separate final deletion authorization,
remove only the identified environment, interactively, and verify its
CloudFormation deletion/status and remaining dependencies. Do not use
`--yes` or `--force`, remove shared SES identities or logs, or delete all
environments merely because the CLI allows it. If the last environment
requires a whole-project delete, stop for exact project approval and verify
all its environments first. See
[Amplify Gen 1 environment commands](https://docs.amplify.aws/gen1/react/tools/cli/teams/commands/).

Run the offline validator tests with:

```bash
python3 -m unittest discover -s terraform -p 'test_validate_retirement_plan.py'
```

## 4. Separately approved, staged execution

1. Freeze preview/build and infrastructure-writing integrations; verify no
   pending or running deployments and preserve required source access.
2. Confirm replacement content, redirects or explicitly accepted URL impact.
   Establish a tested, low-cost transition path with preserved DNS/email.
   Do not cut routing until replacement and rollback are verified.
3. Disable legacy contact intake only after data retention and alternative
   contact arrangements are agreed. Verify no remaining submissions or
   unrelated SES/identity consumers. Consider disabling the exact event source
   before dismantling dependent contact components; preserve data/logs to the
   approved retention boundary. Remove each environment only using the reviewed Gen 1 procedure above,
   retaining dependency and data controls.
4. After redirect/DNS validation, execute the reviewed Terraform hosting or
   full-scope saved plan in dependency order.
   Remove only service-specific DNS/certificate associations once confirmed
   unused; never remove the whole zone simply to stop hosting. Do not revoke
   a certificate used by another service.
5. Reconcile infrastructure state only after live resource read-back and
   separately reviewed changes. A Terraform `plan` is not authorization to
   apply or destroy; retain original configuration and use only the approved
   destroy plan above. Do not manually delete objects still managed by an active
   state without an intentional reconciliation plan. Keep original IaC for
   audit/rollback and record the exact completed retirement separately.
6. Verify no active legacy deployment jobs, previews or dedicated billable
   resources; verify unrelated services, mail, retained public content and
   DNS. Check cost reports after their normal reporting delay. Report residual
   charges and any intentionally retained resources. Do not claim savings or
   complete decommissioning until verified.

A failed gate is a stop condition, not a reason to broaden permissions or
automatically destroy dependencies. The retirement PR is not a deployment,
not a Terraform destroy, and not evidence that AWS resources are gone.

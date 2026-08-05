from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

import typer

# Windows consoles default to cp1252, which can't encode the checkmarks/
# emoji verify() prints. UTF-8 is safe everywhere this runs as a CLI.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from stamp.assertion import AssertionValidationError, build_attestation
from stamp.formats import is_supported_format
from stamp.keygen import (
    TRUST_MODEL_CAVEAT,
    generate_keypair,
    load_certificate_der,
    load_private_key,
    write_keypair,
)
from stamp.sign import sign_document
from stamp.verify import VerifyError, VerifyExitCode, verify_document

app = typer.Typer(
    help="stamp — sign a document with a drafted-by-AI, reviewed-by-human credential."
)


@app.command()
def keygen(
    common_name: str = typer.Option(..., "--name", help="Reviewer/org name for the certificate"),
    org: str = typer.Option(None, "--org", help="Organization name (optional)"),
    out_dir: Path = typer.Option(Path("."), "--out-dir", help="Where to write org.key / org.pub"),
    key_name: str = typer.Option("org", "--key-name", help="Base filename (org.key, org.pub)"),
) -> None:
    """Generate a self-signed ES256 keypair for signing documents."""
    keypair = generate_keypair(common_name=common_name, org=org)
    key_path, cert_path = write_keypair(keypair, out_dir, key_name=key_name)
    typer.echo(f"Wrote {key_path}")
    typer.echo(f"Wrote {cert_path}")
    typer.echo()
    typer.echo(TRUST_MODEL_CAVEAT)


@app.command()
def sign(
    document: Path = typer.Argument(..., help="File to sign"),
    reviewer: str = typer.Option(..., "--reviewer", help="Human reviewer's name"),
    ai: str = typer.Option(..., "--ai", help="AI tool name, e.g. 'Claude'"),
    key: Path = typer.Option(..., "--key", help="Path to the private key (org.key)"),
    cert: Path = typer.Option(..., "--cert", help="Path to the certificate (org.pub)"),
    model: str = typer.Option(None, "--model", help="AI model identifier, e.g. 'claude-fable-5'"),
    role: str = typer.Option(
        "drafted", "--role", help="drafted|edited|translated|summarized|generated-image|other"
    ),
    reviewer_title: str = typer.Option(None, "--reviewer-title"),
    reviewer_org: str = typer.Option(None, "--reviewer-org"),
    review_scope: str = typer.Option(
        "full", "--review-scope", help="full|partial|facts-only|none-disclosed"
    ),
    statement: str = typer.Option(None, "--statement", help="Custom attestation statement"),
    review_date: str = typer.Option(None, "--review-date", help="YYYY-MM-DD, defaults to today"),
) -> None:
    """Sign a document, writing a <document>.c2pa sidecar."""
    if not document.exists():
        typer.echo(f"error: {document} does not exist", err=True)
        raise typer.Exit(code=VerifyExitCode.ERROR)
    if not is_supported_format(document):
        typer.echo(
            f"error: {document.suffix} is not a supported format (pdf, docx, txt, md)",
            err=True,
        )
        raise typer.Exit(code=VerifyExitCode.ERROR)

    try:
        attestation = build_attestation(
            ai_name=ai,
            ai_model=model,
            ai_role=role,
            reviewer_name=reviewer,
            reviewer_title=reviewer_title,
            reviewer_org=reviewer_org,
            review_date=review_date or datetime.date.today().isoformat(),
            review_scope=review_scope,
            statement=statement,
        )
    except AssertionValidationError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=VerifyExitCode.ERROR) from exc

    private_key = load_private_key(key)
    certificate_der = load_certificate_der(cert)

    result = sign_document(document, attestation, private_key, certificate_der)
    typer.echo(f"Signed. Wrote {result.sidecar_path}")


@app.command()
def verify(
    document: Path = typer.Argument(..., help="File to verify"),
    json_output: bool = typer.Option(
        False, "--json", help="Print machine-readable JSON instead of text"
    ),
) -> None:
    """Verify a document's stamp. Exit codes: 0 valid, 1 invalid, 2 error."""
    try:
        result = verify_document(document)
    except VerifyError as exc:
        if json_output:
            typer.echo(json.dumps({"error": str(exc)}))
        else:
            typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=VerifyExitCode.ERROR) from exc

    if json_output:
        typer.echo(
            json.dumps(
                {
                    "valid": result.valid,
                    "reason": result.reason,
                    "self_signed": result.self_signed,
                    "certificate_subject": result.certificate_subject,
                    "manifest": result.manifest,
                }
            )
        )
    else:
        if result.valid:
            trust = (
                "SELF-SIGNED (identity not independently verified)"
                if result.self_signed
                else "CA-issued"
            )
            typer.echo(f"✅ VALID — signed by {result.certificate_subject} [{trust}]")
            if result.manifest:
                attestation = next(
                    (
                        a["data"]
                        for a in result.manifest.get("assertions", [])
                        if a["label"] == "ai.ketriumlabs.attestation"
                    ),
                    None,
                )
                if attestation:
                    typer.echo(f"   AI tools: {attestation.get('ai_tools')}")
                    typer.echo(f"   Reviewed by: {attestation.get('human_reviewer')}")
                    typer.echo(f"   Review date: {attestation.get('review_date')}")
                    typer.echo(f"   Statement: {attestation.get('statement')}")
        else:
            typer.echo(f"❌ INVALID — {result.reason}", err=True)
            raise typer.Exit(code=VerifyExitCode.INVALID)


def main() -> None:
    app()


if __name__ == "__main__":
    main()

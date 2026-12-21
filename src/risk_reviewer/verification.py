from risk_reviewer.schemas import ReviewResult, VerificationResult

def verify_cited_lines(diff: str, review: ReviewResult) -> VerificationResult:
    diff_lines = diff.split('\n')

    result = VerificationResult(passed=False)

    for finding in review.findings:
        if not finding.cited_lines:
            result.errors.append("Finding has no supporting evidence")
            continue

        for cited_line in finding.cited_lines:
            if cited_line not in diff_lines:
                result.errors.append(f'{cited_line} is not present in the original diff')

    result.passed = len(result.errors) == 0

    return result
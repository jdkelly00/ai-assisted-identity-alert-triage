# AI-Assisted Identity Alert Triage

A Python home lab for investigating sign-ins around an account's scheduled offboarding cutoff. The lab joins fictional sign-in, offboarding, and access records, then generates a timeline and a rules-based incident ticket. A separate, manual AI step drafts a ticket from the same evidence. An analyst checks the draft and makes the disposition decision.

[See the investigation and sample results](examples/evaluation.md).

## 1. Set up the project

Unzip the download, open the `ai-assisted-identity-alert-triage` folder in your editor, and open a terminal in that folder. Use Python 3.10 or newer and Git if you want to publish. The Python scripts use the standard library.

```bash
python3 --version
git --version
```

On Windows, replace `python3` with `py -3` if needed.

## 2. Run a practice investigation

```bash
python3 triage.py
```

Open `output/development/evidence.json` and find case `D-S01`. Trace the successful sign-in back to the matching rows in `data/development/`. Then open `output/development/baseline.json` and compare its recommendation with yours.

| Input | What each row represents |
| --- | --- |
| `sign_ins.csv` | One authentication attempt, with event ID, account ID, time, and success or failure. |
| `offboarding.csv` | One scheduled access cutoff per account. A missing row means the cutoff is unknown. |
| `account_access.csv` | An account and group snapshot at a specific time. An empty group field means the record lists no group. |

The script normalizes timestamps to UTC and selects the latest snapshot at or before the sign-in. A snapshot describes its observation time. The CSV represents a sample of evidence, and access assigned in a snapshot does not establish application use.

This lab reviews one sign-in per ticket. Its policy is intentionally scoped to the offboarding rule:

| Evidence | Lab disposition |
| --- | --- |
| Missing scheduled cutoff | Review and confirm the cutoff. |
| Sign-in before the cutoff | Close this offboarding alert. |
| Successful sign-in at or after the cutoff | Escalate to the identity team. |
| Failed sign-in at or after the cutoff | Review the failed attempt. |

## 3. Run the evaluation and unit tests

```bash
python3 triage.py --data-dir data/evaluation --output-dir output/evaluation
python3 evaluate.py
python3 -m unittest discover -s tests -v
```

The included evaluation compares the six baseline tickets with the included ChatGPT drafts. It checks disposition and exact evidence-ID sets. Read the ticket text separately for factual support, appropriate uncertainty, and an actionable next step. A matching evidence ID can still be attached to an unsupported statement.

To see the checks in action, start with `E-S05`. Its sign-in and cutoff are the same instant even though the source CSVs use different timezone offsets. The only access snapshot is five minutes later, so it does not establish access status at the sign-in. Then read `E-S06`, where an older disabled snapshot and a later successful sign-in justify requesting account change history.

## 4. Run the AI step yourself

1. Start a fresh AI chat and paste the contents of `output/evaluation/ai_input.md`. It contains the prompt and evidence. Keep the answer key and baseline tickets out of the input.
2. Copy the returned JSON array into `output/evaluation/my_ai_drafts.json`. Copy the JSON itself if the chat wraps it in a code fence.
3. Compare your drafts with the included baseline.

   ```bash
   python3 evaluate.py --drafts output/evaluation/my_ai_drafts.json
   ```

4. Review the prose against `evidence.json`. For each ticket, check the outcome and timing, whether the draft invents any facts, and what evidence the analyst should request next.
5. Add one new case in a copy of the evaluation folder and write its expected disposition and evidence IDs before running it. One useful extension is a later snapshot with different group access. Verify the ticket uses the snapshot available at sign-in. Save the new case and your actual results if you plan to discuss them in an interview.

The included `examples/ai_drafts.json` captures one ChatGPT sample prepared with this starter. It demonstrates the workflow on six synthetic cases. It is a small, single-run evaluation prepared by the same assistant that built the lab. Use synthetic records for your own run and for anything you publish.

## 5. Put it on GitHub

1. Sign in to [GitHub](https://github.com/), select **New repository**, and name it `ai-assisted-identity-alert-triage`. Choose **Private** while you review it, or **Public** when you're ready to use it as a portfolio link. Leave the README, license, and .gitignore initialization options unselected because you're importing a local project.
2. From a terminal in the extracted project folder, commit the starter and push it. Replace the sample URL with the HTTPS URL shown by GitHub. Run `git status` to review the staged files before committing.

   ```bash
   git init -b main
   git add .
   git status
   git commit -m "Build identity alert triage lab"
   git remote add origin https://github.com/YOUR-USERNAME/ai-assisted-identity-alert-triage.git
   git push -u origin main
   ```

3. Refresh the GitHub repository page and verify that the README, source files, synthetic data, tests, and examples are visible. If you publish it for employers, open the link in a signed-out browser to confirm it works.
4. If Git prompts for your name and email before the first commit, you can set them for just this repository and retry the commit:

   ```bash
   git config user.name "Your Name"
   git config user.email "YOUR-COMMIT-EMAIL"
   ```

[GitHub's guide to adding locally hosted code](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)

## Ready to discuss in an interview

Walk through one case from the CSV rows to the final ticket, explain what the timestamps support, and describe how you verified the AI draft. An example answer is included in the [evaluation notes](examples/evaluation.md). Put the repository on your résumé once you've run the lab, reviewed the drafts, and can explain the changes or test cases you contributed.

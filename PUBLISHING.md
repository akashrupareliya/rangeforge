# Private GitHub publication

Intended owner verified through the connected account: **akashrupareliya**. Intended repository: **rangeforge**, private.

Source publication is verified at https://github.com/akashrupareliya/rangeforge, owned by akashrupareliya and private. GitHub CLI was securely authenticated through the official browser flow. Do not paste passwords, personal access tokens, MFA codes or recovery codes into chat or files.

For future authentication renewal, use the official GitHub CLI browser flow:

```text
gh auth login --hostname github.com --git-protocol https --web
gh api user --jq .login
```

Verify the returned owner is the intended account before publishing. From this repository folder, after tests and a local commit:

```text
git push -u origin main
gh repo view --json nameWithOwner,isPrivate,url
git rev-parse HEAD
gh api repos/akashrupareliya/rangeforge/commits/main --jq .sha
```

The local and remote SHAs must match, isPrivate must be true, and nameWithOwner must be akashrupareliya/rangeforge. If a repository already exists, inspect it before adding or changing a remote; never overwrite its history. The ZIP excludes .git, virtual environments, data and vaults. Keep your market exports and credentials out of commits.

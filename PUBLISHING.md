# Private GitHub publication

Intended owner verified through the connected account: **akashrupareliya**. Intended repository: **rangeforge**, private.

The private repository has been created at https://github.com/akashrupareliya/rangeforge. Source upload is pending secure GitHub CLI authorization. The current connector cannot access the new private repository. Do not paste passwords, personal access tokens, MFA codes or recovery codes into chat or files.

If completing publication locally, use the official GitHub CLI browser flow:

```text
gh auth login --hostname github.com --git-protocol https --web
gh api user --jq .login
```

Verify the returned owner is the intended account before publishing. From this repository folder, after tests and a local commit:

```text
git remote add origin https://github.com/akashrupareliya/rangeforge.git
git push -u origin main
gh repo view --json nameWithOwner,isPrivate,url
git rev-parse HEAD
gh api repos/akashrupareliya/rangeforge/commits/main --jq .sha
```

The local and remote SHAs must match, isPrivate must be true, and nameWithOwner must be akashrupareliya/rangeforge. If a repository already exists, inspect it before adding or changing a remote; never overwrite its history. The ZIP excludes .git, virtual environments, data and vaults. Keep your market exports and credentials out of commits.

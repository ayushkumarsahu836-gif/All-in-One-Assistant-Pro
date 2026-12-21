# Putting this project on GitHub

The folder is already a complete repository: it has the code, the README, the
licence, the tests and a `.gitignore`. Nothing needs editing first.

Two ways follow. The first uses the GitHub website and Git; the second uses the
`gh` command line tool. Both are keyboard only.

## Before you start

- A GitHub account.
- Git for Windows from git-scm.com. During setup, keep the default options and
  press Enter through the screens.
- Your name and email for commits, once, in a Command Prompt:

      git config --global user.name "Ayush Kumar Sahu"
      git config --global user.email "your-address@example.com"

  Use the email you want shown on the commits. If you would rather not show a
  real address, GitHub gives you a no-reply address in Settings, Emails.

## Way one: the website, then push

1. On GitHub, press the plus button at the top right, choose New repository.
2. Name it `All-in-One-Assistant-Pro`.
3. Choose Public.
4. Do not add a README, a .gitignore or a licence: the folder already has all
   three. Adding them on the website causes a conflict on the first push.
5. Create the repository. Copy the address it shows, which looks like
   `https://github.com/YOUR-NAME/All-in-One-Assistant-Pro.git`.
6. In a Command Prompt, go into the project folder and run these four lines,
   one at a time:

       git init
       git add .
       git commit -m "First version of All-in-One Assistant Pro"
       git branch -M main

7. Connect the folder to GitHub. Replace the address with yours:

       git remote add origin https://github.com/YOUR-NAME/All-in-One-Assistant-Pro.git

8. Push:

       git push -u origin main

   Git asks for a username and a password. The password must be a personal
   access token, not your GitHub password: Settings, Developer settings,
   Personal access tokens, Tokens (classic), Generate new token, tick `repo`,
   copy the token, paste it as the password. The token is shown once.

## Way two: with the gh tool

1. Install GitHub CLI from cli.github.com.
2. In a Command Prompt, inside the project folder:

       git init
       git add .
       git commit -m "First version of All-in-One Assistant Pro"
       git branch -M main
       gh auth login
       gh repo create All-in-One-Assistant-Pro --public --source=. --push

`gh auth login` walks you through a browser sign-in with the keyboard.

## After the first push

- Check that the README appears on the repository page. That is the page
  people land on.
- Add topics on the repository page: `accessibility`, `screen-reader`,
  `python`, `windows`, `assistant`, `nvda`, `jaws`. Topics are how people find
  it.
- The Issues tab is already the place for bug reports. The bug report section
  in CONTRIBUTING.md tells people what to include.
- When you change something, run the tests first:

      python -m unittest discover -s tests -t . -v

- Then commit and push:

      git add .
      git commit -m "Say what changed"
      git push

## If git complains about the default branch

Newer Git may call the first branch `master`. The `git branch -M main` line
above renames it to `main`, which is what GitHub expects.

## What must never be committed

The `.gitignore` already blocks the files the assistant writes on your own
computer: `config.json`, `notes.json` and `errors.log`. Never add a settings
file, a password, a token or a personal document to the repository. If one is
committed by accident, change the password or token immediately: deleting the
commit does not remove it from the history.

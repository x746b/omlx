cd ~/opt/omlx
brew update
brew unpin omlx && HOMEBREW_NO_INSTALL_CLEANUP=1 brew upgrade omlx && brew pin omlx
scripts/brew-apply-prs.sh --status                  # expect "Applied: none" + warning
scripts/brew-apply-prs.sh --check 5436 5437 5455
scripts/brew-apply-prs.sh 5436 5437 5455
scripts/brew-apply-prs.sh --status                  # expect "Applied: 5437 5455" on 0.8.4
--with-grammar carries over automatically.
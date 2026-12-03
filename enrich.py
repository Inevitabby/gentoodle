#!/usr/bin/env python
# Enrich with dependencies and star count

# HAS STAR COUNT
# (star count is visible on the page mapped by gentoolkit)

# codeberg
#  - https://codeberg.org/api/v1/repos/{}
#  - stars_count

# GITLAB (requires encoding), uses star_count
# 
# freedesktop-gitlab
#  - gitlab.freedesktop.org/api/v4/projects/{}
# gitlab
#  - gitlab.com/api/v4/projects/{}
# gnome-gitlab
#  - gitlab.gnome.org/api/v4/projects/{}
# kde-invent
#  - invent.kde.org/api/v4/projects/{}
# heptapod
#  - foss.heptapod.net/api/v4/projects/{}

# github
#  - api.github.com/repos/{}
#  - stargazers_count

# google-code
#  - https://storage.googleapis.com/google-code-archive/v2/code.google.com/{}/project.json
#  - stars

# hackage
#  - https://hackage.haskell.org/package/{}/votes
#  - numVotes

# Convoluted: (links-to repos with stars)
# - cpan
# - cpan-module
# - pypi
# - rubygems 
#
# Nearly all packages with pypi or rubygems remotes have GitHubs and Codebergs listed, but some packages only list pypi or rubygems
#
# $ jq -r 'to_entries[]
#   | select(.value.remote_ids | length > 0)
#   | select(.value.remote_ids | keys | all(. == "pypi" or . == "rubygems"))
#   | "\(.key)\t\(.value.remote_ids | keys | join(","))"' packages.json
# 
# EXAMPLE: Nikola has no source listed in the metadata, but has a GitHub with 2.7k stars (github.com/getnikola/nikola)
# - UGH! FUCK MY CHUNGUS LIFE!

# BEHAVIOUR
#
# Projects with multiple valid remote_ids should have their stars tallied.
#
# e.g., app-accessibility/emacspeak has 42 stars on Google Code Archive and 287 stars on GitHub, which means it has a total of 329 stars.


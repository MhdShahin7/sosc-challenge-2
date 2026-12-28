# AI-LOG

## 1. Tool and model
for this i did the whole thing in Hy4.1 flash (free on opencode)
and its an open weight model https://huggingface.co/tencent/Hy4.1-flash
I checked that Tencent put the model files there so it counts as open source for
the challenge

## 2. Prompt that helped the most
i did my first prompt with all the required context so that the ai can have a better understanding right from the get go rather than splitting it and possibly wasting output tokens so my first prompt was the most helpfull
it helped a lot cause i put most of the pdfs requirement right into it in the beginning so it cant hallucinate later on

"hey so for sosc challenge 2 i need a small tool that makes open source easier for beginners
the problem i picked: a beginner clones a repo, opens the LICENSE file, sees a wall of legal text
and has no idea if they're actually allowed to use, modify or share the code
can we make a small python 3 script (stdlib only pls, no pip installs) that takes a folder path,
finds the LICENSE / COPYING file, works out the license for the common ones (MIT, Apache, GPL,
BSD, MPL, Unlicense) and prints a short plain english "you can / you must / watch out" summary?
if it has no clue what the license is just say so honestly instead of guessing, and add a
"not legal advice" note
i also want the bonus so add one feature that actually calls an AI API (openrouter free model is
fine) for the unknown or tricky license case, key from an enc file
before coding give me a short plan so i can check it, then build it in small steps and commit
after each step that works. add a few tiny sample license files + a quick test so we can check it
on a known license and on something it should NOT recognize
also write README.md with the problem, what the tool does, every step to run it from cloning the
repo (i'll follow it literally), plus how to add the API key and how to like use the tool"

## 3. When the AI was wrong
one of it was my mistake i misspelled .env to .enc and the ai didnt fact check and saved as is
it shouldve double checked and understood my intention
after that it put my main computer name on the path which is a bad thing cause it can potentially contain personal stuff
Later the --ai command failed on Windows because of fancy Unicode punctuation
and empty answers from the free model so we added console_safe() and 3 retries
 I found these by actually running the commands and checking the repo
for personal details.

## 4. Decisions I made myself
I chose the topic myself and the ai implementation and insisted to use stdlib so the user doesnt have to download external dependencies
so a user can just clone and run easy enough

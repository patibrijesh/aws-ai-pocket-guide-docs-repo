# AWS AI Pocket Guide: lesson files

The app downloads `manifest.json` and any lesson file that has changed. Lessons are written from the AWS documentation; each fact carries its source page.

`videos.json` is the Watch list. Edit it to add videos: `id` is the 11 characters after `v=` in a YouTube link; `title` and `kind` are required.

`news.json` is written every day by the News workflow from AWS announcement, blog and YouTube feeds.

`extra_words.json` holds translations of the news and of lesson sentences added since the language files were made. `tools/extra_words.py missing` lists what is still to be translated.

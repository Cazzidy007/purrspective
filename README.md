# Purrspective 🐾

One cat GIF and one happy thought, in my inbox every morning.

![A morning email](docs/preview.png)

- **243 hand-picked cats**, gorgeous and derpy, each with a thought written for that exact cat.
- **No AI cats.** Every GIF was already online by 2021, and nearly all by 2018.
- **No repeats** until every cat has had a turn, about eight months. Holiday cats show up on their day.
- **Seven derpy drawn cats** take turns holding up the picture. Gmail ignores custom fonts, so the lettering is drawn as images.
- Plain Python, nothing to install. GitHub Actions does the sending.

## Set it up

Add these under **Settings > Secrets and variables > Actions**:

| Secret | Value |
|---|---|
| `EMAIL_USER` | the Gmail address that sends |
| `EMAIL_APP_PASSWORD` | a [Gmail app password](https://myaccount.google.com/apppasswords), not the normal password |
| `EMAIL_TO` | who gets the cat (optional, defaults to `EMAIL_USER`) |

Then **Actions > Daily cat > Run workflow** sends today's.

## Try it locally

```
python purrspective.py preview 2027-01-01
python purrspective.py check
```

Add a cat by adding a line to `cats.json`, then run `python tools/draw.py` to draw its lettering (needs `pip install playwright pillow` and Chrome). Give it `"on": "MM-DD"` to save it for one day of the year.

GIFs are linked from [The Cat API](https://thecatapi.com) and [CATAAS](https://cataas.com), not stored here. They belong to their owners.

Lettering: [Bagel Fat One](https://fonts.google.com/specimen/Bagel+Fat+One) and [Grandstander](https://fonts.google.com/specimen/Grandstander), both under the SIL Open Font License.

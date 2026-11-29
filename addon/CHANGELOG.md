# Changelog

## 0.43.1
- **Saved AI recipes come back more often.** The AI now marks garnishes and
  finishing touches (a scatter of parsley, a wedge of lemon) as optional
  extras even when you have them in. Before, anything in stock at the time
  was treated as essential, so a recipe made on a well-stocked day often
  stopped being suggested once one garnish ran out. Steps that use an
  optional extra are worded to work without it.
- An ingredient you picked to use up is never marked optional.
- Only recipes made from this version on benefit; saved ones are unchanged.
  "Optional extra" on hand-made recipes already worked this way.

## 0.43.0
- **Worth picking up.** A new page, linked from Stock by one quiet line
  ("4 things worth picking up") when there's something on it. It lists what
  you're out of that you'd probably want on your shopping list: anything that
  ran out in the last three weeks, things you usually have in, and things you
  often cook around. Each says why it's there. It's worked out from your own
  history and recipes, with no AI involved.
- *Got it* puts an item back in stock. × hides it until it next runs out.
  Both can be undone. *Copy as text* copies the list, one item per line, to
  paste into whatever you shop from.
- **Staples in "Used anything up?"** After cooking, the recipe's staples get
  a row of their own. Marking one only adds it to Worth picking up: it stays
  a staple and recipes still treat it as in. Scanning a receipt or pasting a
  list that includes it clears it again.
- Stock now keeps a simple history of what goes in and out, starting from
  this version. Undoing a change straight away leaves no trace. "Things you
  usually have in" needs a few weeks of that history before it shows much;
  until then, recipes you've chosen fill the gap.
- Stock search lists things you usually have in first.

## 0.42.1
- **A calmer, drawn version trail.** A straight line of versions is always
  one row, whichever version you're on. A branch only appears once a version
  has actually been made from an earlier one, and it's joined to that version
  by a line instead of "↳ from v1". The line from the original to the version
  you're on is lit.
- *New version* is now a small **+** beside the version you're viewing: a
  new version is made from that one. On an older version, "This is v1. The
  newest is v3. Go to v3" is one quiet line rather than a box.

## 0.42.0
- **New versions of your own recipes.** Hand-made and imported recipes now
  have *New version* too, the same as AI ones. The new version is written by
  the AI; *Edit recipe* is still how you fix the original by hand.
- **Allergies and dislikes on those versions.** Your own recipes weren't
  written around anyone's tags, so a new version uses the whole household's
  allergies and dislikes only to stop the AI *adding* any of them. Anything
  already in the recipe stays unless you ask. Diet preferences aren't
  applied.
- **The credit carries over.** A version of an imported recipe says "AI
  version of a recipe from bbcgoodfood.com" and links to the original (or
  uses your "where it's from" note).
- In Recipes, a refined recipe still turns up when you filter by *Imported*
  or *By hand*.

## 0.41.0
- **Branching versions.** *New version* now works from any version, not just
  the newest. A version made from an earlier one starts its own row in the
  trail ("↳ from v1"); a straight line of versions looks as it did. Numbers
  are the order versions were made in and never change. On an older version,
  the note says which is newest, with a button to go there.
- **Stick to what's in stock.** A box on *New version*, ticked by default.
  Ticked, anything new comes from what you have, and what's already in the
  recipe stays even if you've run out of it. An ingredient you name in the
  request is used even when you don't have it. Untick it for free rein. The
  *No extras* chip is now *Make it work with what I've got*, which swaps out
  what you don't have.
- **Remove a version.** In ⋯, *Remove this version* on the last version of a
  branch (not the original). It goes to the Archive and can be restored. On
  a recipe with versions, archiving says *Archive recipe (all 3 versions)*
  and takes them all; restoring brings them all back. Archiving the newest
  version no longer hides the rest.
- **What changed.** A later version shows "From v1, you asked: …" and a line
  worked out from the ingredients: what was added (and whether you have it),
  what was dropped, and any change in servings.
- **Questions go to @kitchen.** If a new-version request reads like a
  question or a swap, the confirmation offers *Ask @kitchen* instead, which
  answers in the notes without rewriting the recipe. *Make vN anyway* still
  goes ahead.
- **Suggestions use every version.** The wizard and the home page's "you
  could make" line can offer any version that's cookable, one card per
  recipe: the newest if it fits, otherwise the newest one that does, with a
  small "v2" badge when it isn't the newest.

## 0.40.1
- On an ingredient's page, *Save* now floats at the bottom of the screen the
  whole way down, like the other Manage pages, instead of stopping above the
  *Kinds* section.

## 0.40.0
- **Links to the docs, where they help.** Help text that explains something
  less obvious (merging, kinds, staples, ingredient links, receipts,
  importing, how diets combine, categories, usage, versions) now ends with a
  quiet "More on … ↗" that opens the matching part of the docs. There's also
  a *Help ↗* link in the menu. Set `MY_KITCHEN_DOCS_URL` to point them
  elsewhere, or to an empty value to turn them all off.
- **New installs start with a few kinds:** red onion is a kind of onion, new
  potatoes of potatoes, cherry tomatoes of tomato. Existing catalogues
  aren't changed.

## 0.39.0
- **Kinds of an ingredient.** Fusilli, spaghetti and penne can each be *a
  kind of* pasta. A recipe that asks for pasta is then cookable with any of
  them in stock, and its tick says which ("In stock (Fusilli)"). A recipe
  that asks for spaghetti still needs spaghetti. Add kinds from the general
  ingredient's page (*Kinds* → *+ Add kinds*, several at once), or set *A
  kind of* on the specific one. One level only.
- **Clearer editing for "or" lines.** *Edit links* on a line like
  "cauliflower or broccoli" now shows both links as rows, each with *Change*
  and *Unlink* or *Remove*, plus *Add the other ingredient*. The search only
  opens once you've picked which one to change, so it can't replace the
  wrong one. Other lines edit as before.
- **Reactivate in bulk.** Retired ingredients can be selected like the rest
  (press and hold, or *Select all* on the Retired list), with *Reactivate*
  as the action and Undo after. A selection is either active or retired
  ingredients, never both.
- **Reactivate is on a retired ingredient's page**, in a *Retired* notice at
  the top, instead of behind ⋯.

## 0.38.0
- **Merge duplicate ingredients.** An ingredient's ⋯ menu has *Merge into…*,
  for when you have the same thing twice ("Baby button mushrooms" and "Button
  mushrooms"). Pick the one to keep: every recipe line linked to the
  duplicate moves across, the kept one counts as in stock if either was, and
  the duplicate is removed. Nothing ends up unlinked.
- **"Cauliflower or broccoli" can link both.** When a recipe line says "or"
  and both ingredients are in your catalogue, the line links both, and either
  one in stock is enough to cook it. New imports and generated recipes do
  this automatically; on an existing recipe, use *Edit links* and *Link the
  other one too*. Only lines that say "or" can have a second link, and only
  one.
- **Deleting an ingredient no longer hides problems.** Its recipe lines are
  properly unlinked, so the recipe says so and *Unlinked ingredients* lists
  it. Lines left pointing at ingredients deleted before this update are
  fixed when you update. Deleting or retiring an ingredient that recipes use
  now tells you how many, and an ingredient's page shows "used in N recipes".
- **Pick-one pairs are no longer in *Unlinked ingredients*,** and their
  recipes don't show the unlinked note: a recipe you haven't chosen never
  comes up in suggestions, so its links don't matter.

## 0.37.0
- **See what's in stock on a recipe.** Each ingredient line has a mark where
  the bullet would be: a green tick if you have it (staples count), a small
  pink dot if you don't, and a dash if the line isn't linked to your
  catalogue. An optional extra you don't have gets no mark, since it never
  stops you cooking. Linking a line updates its mark straight away, and the
  marks refresh when you come back from the stock page.
- **Keep the screen on while you cook.** A *Keep screen on* button sits on the
  recipe's first method heading. Tap it and your phone won't dim while the
  recipe is open; tap again to stop. It only shows where the browser supports
  it (HTTPS).
- **Where a recipe is from.** Recipes you write or import have a *Where it's
  from* field ("Mum's cookbook"), shown under the title and on the print
  view. On a web import it replaces the site's name and still links to the
  page. AI recipes now say *AI generated*.
- **Save is always in reach when editing.** *Save* and *Cancel* float at the
  bottom of the recipe form (they step aside while the keyboard is open), and
  leaving with unsaved changes asks first. When editing, *Cancel* and the back
  link return to the recipe rather than the Recipes list.
- **Take a photo from inside the app.** Receipt scanning and recipe-from-a-
  photo now offer *Take a photo* (opens the camera) alongside *Choose a
  photo*. Recent Android phones don't offer the camera from the photo picker.
- **New installs start with more useful categories:** Meat, Fish, Beans &
  pulses and Other protein; Pasta, Bread, Grain and Other carb; Oil & vinegar;
  and Baking split out of Pantry. Existing catalogues aren't changed. Category
  names are shared across sections, and the error now says where a name is
  already used.

## 0.36.6
- **Find recipes with unlinked ingredients.** When any recipe has an ingredient
  line that isn't linked to your catalogue, the Recipes filters gain a last
  group, *Needs a hand*, with *Unlinked ingredients*. Pick it for a to-do list
  ("3 recipes have unlinked ingredients"): open each, use *Link it*, and come
  back. The group disappears once everything is linked.

## 0.36.5
- **The filter button works while you've typed something.** It always shows
  every filter, and picking one keeps your search, so "brown sugar" plus
  *Dessert* works in either order.

## 0.36.4
- **Filters have their own button** at the end of the Recipes search box. It
  opens the filters without the keyboard, and tapping it again closes them.
  It turns teal while any filter is on.
- **Tapping the search text only searches.** Filter options appear just for
  what you type ("din" offers Dinner), so the list stays in view.
- **Smaller filter pills**, so the panel takes up less of the screen.

## 0.36.3
- **Search by ingredient.** Type an ingredient's name in the Recipes search
  box, say "brown sugar", and recipes that use it show alongside any with it
  in the title. The count line tells you: "3 recipes use brown sugar".
- **Lighter recipe rows.** The source mark is now a small petal in its own
  column, so titles and their details line up. Petal marks are used
  everywhere the source is shown.
- **The filter panel opens in place** and pushes the list down, without the
  teal outline. Title results stay in view while you type.
- Fixed square corners on the search box and on the receipt cropper's shaded
  strips.

## 0.36.2
- **Recipes is one list, newest first.** The AI / by hand / imported groups
  are gone; each row's coloured dot still shows where it came from. Favourites
  works the same way.
- **Tap the search box to see every filter at once**: who made it, meal,
  cuisine and cook. One tap adds a filter, so your own recipes are two taps
  away. A count shows while filtering, with *Clear*. The filter is kept when
  you open a recipe and come back.
- **Tidier rows:** meal, cuisine, cook, when ("today", "yesterday") and
  quick or relaxed. The servings figure is gone, since every recipe scales.
- **Recipes that can't be suggested now say so.** If an ingredient line isn't
  linked to your catalogue, the recipe can't be checked against your stock and
  won't come up in suggestions. A note under *Ingredients* says how many lines
  need linking, and *Link it* takes you to the first. Imported recipes show
  the same note while you check them.
- **Water is now a staple** in the starting catalogue, so recipes that list it
  can be suggested. Existing installs: add *Water* as a staple yourself
  (*Manage → Ingredients*) and link it on any recipe that shows the note.

## 0.36.1
- **Check every line of a receipt.** The sheet after a receipt scan or a
  pasted list now shows every line it read, with the receipt's own text,
  grouped: *Add to stock*, *Needs a hand*, *Already have* (in stock or a
  staple) and *Skipped* (not food, folded away). Before, things already in
  stock were only counted, so a wrong match there couldn't be seen.
- **Tap any line to change it.** Pick the right ingredient, add a new one, or
  skip the line, and it moves to the right group by itself. That covers a
  wrong match, and a food item the AI took for something else.
- The tick box on each *Add to stock* line now just means add it or not.

## 0.36.0
- **Use your own model (untested).** A new provider, `openai_compatible`,
  works with any server that speaks the OpenAI chat API: Ollama, LM Studio,
  llama.cpp, or a service like OpenRouter. I haven't been able to test it
  with a real model, and it will only be as good as your model. Smaller
  models are less reliable with allergy rules, so check. See the add-on
  docs.
- New options: `llm_base_url`, `llm_api_key`, `llm_images` (whether your
  model reads images), and `llm_job_timeout_minutes`, which lets a slow model
  take longer before a generation counts as stuck. The default stays at 5
  minutes.

## 0.35.0
- **Add a recipe from a photo.** *Add a recipe → From a photo*: photograph
  a cookbook page or a handwritten card. A recipe that runs over the page is
  fine: add up to four pages and they're read together, so the ingredients on
  one page and the method on the next come back as one recipe.
- **Which recipe?** If a page shows more than one recipe, say which you want.
- As with web imports, it opens in the recipe form to check before saving.
  The recipe shows "from a photo" on its page and when printed. The photos
  are shrunk on your phone and aren't kept.
- Only offered when your AI provider can read images.
- Includes a small database update (how an imported recipe came in). It runs
  automatically.

## 0.34.1
- **Add a recipe**, in place of *Create a recipe* on the Recipes page, opens a
  choice: *Write it yourself* or *Import from the web*.
- **Imported recipes now appear on the Recipes page**, in their own
  *Imported* group, and can be edited from the recipe's ⋯ menu.
- Pages for adding and editing recipes now highlight *Recipes* in the
  navigation, not *Cook*.

## 0.34.0
- **Import a recipe from a website.** On *Create a recipe*, follow *Got it on
  a website? Import it*, and paste a link. My Kitchen lays it out as
  ingredients, prep, cook and tips, keeping the recipe's own wording and
  quantities (US cups and °F become grams and °C). It opens in the recipe
  form for you to check before anything is saved.
- **Or paste the text.** For a site that won't share its page, or a recipe
  from a message or a note, paste the text instead.
- **Imported ingredients keep their wording** ("2 garlic cloves, crushed"),
  linked to your catalogue where My Kitchen recognises them. A line can stay
  unlinked, and you can link it later on the recipe page.
- Imported recipes show where they came from ("from bbcgoodfood.com"), on the
  recipe page and when printed, and can be edited like your own.
- Includes a small database update (where a recipe came from). It runs
  automatically.

## 0.33.0
- **Scan a receipt.** On the Stock page, tap the receipt icon in the search
  box, take or choose a photo, and drag the two bars to just the item lines.
  Only that part is sent, it's read by an AI model, and it isn't stored. What
  it finds opens in the same sheet as a pasted list: tick, untick, and mark
  them as in stock.
- **Better guesses for odd lines.** Lines that can't be matched show the AI's
  guess ("Dragon fruit?"). Tap one, and *Add as new* is ready with the name
  and category filled in.
- **Pasted lists get the same help.** Lines My Kitchen can't match on its own
  are read by the AI too. Only those lines are sent, as text.
- Receipt and list reads have their own daily limit (default 10 per person)
  and show on the Usage page. Set `receipt_scanning: false` to hide receipt
  scanning entirely. See the add-on docs for what's sent where.
- Includes a small database update (a table for counting these calls). It
  runs automatically.

## 0.32.0
- **Add several things to stock at once.** Type a list into the stock search
  ("milk, eggs, leeks") or paste one, such as an online order email. The
  search offers *Add these N items*. A sheet shows what it found, already
  ticked: untick anything you don't want and tap *Mark as in stock*. *Undo*
  puts it all back.
- **Nothing gets lost.** Lines it couldn't recognise sit under *Needs a hand*.
  Tap one to say what it was: pick from your catalogue, add it as a new
  ingredient, or skip it. If you untick one of its guesses, that line comes
  back here too.
- **Used anything up?** At the end of a recipe's method, one quiet line opens
  the same sheet with that recipe's ingredients that are in stock. Tap
  what's run out. *Undo* is there if you tap the wrong one.

## 0.31.0
- **A new line on the home page every visit.** The big "My Kitchen" title is
  replaced by a rotating line, sometimes about you or what's in stock
  ("Leeks and chicken in. Something good will come of that.").
- **What you could make right now.** Under *Lets Cook*, one quiet line says
  how many saved recipes you can cook with your current stock. Tap it to see
  them. It isn't shown when there are none.

## 0.30.2
- **A calmer top to the recipe page.** Fewer bubbles between the title and
  the ingredients:
  - *Favourite* is a star in the top bar (pink when on).
  - Meal type, cuisine and time are one plain line under the title
    ("Dinner · Italian · relaxed"). Tags you haven't set don't show.
    *Edit tags* is in the ⋯ menu.
  - The short description reads as the opening line, and the intro as plain
    text, with no card.
  - *Serves* sits in the Ingredients heading as a light − 2 + stepper. The
    separate "Serves 2." line has gone.
  - *Edit links* sits at the end of the ingredient list and reads *Done
    editing links* while it's on.
- **Scaling note on one line.** After changing serves, a single line reads
  "Scaled from 2 · the method's amounts are for 2 · Reset". The *Rewrite the
  method for this many* prompt has gone: the scaled amounts are enough.

## 0.30.1
- **Swipe left to archive** a recipe on the Recipes page. A pink *Archive*
  shows behind the row as it slides. Let go past about 40% of the way and it
  archives; short of that it springs back. A *Pick one* row archives both
  recipes. A toast offers *Undo*.
- **Archive several at once.** Press and hold a row (or ⋯ → *Select
  recipes*), tap more, and use *Archive* in the bar at the bottom. Each group
  has *Select all*, which respects the filter. One *Undo* brings them all back.
- No confirmation step: archiving is fully reversible, with *Undo* or the
  Archived page.
- The Recipes page's *Archive* link now reads *Archived*.

## 0.30.0
- **Select several ingredients at once.** On Manage → Ingredients, press and
  hold an ingredient (or use ⋯ → *Select ingredients*). Taps then select
  instead of opening, and each category gets *Select all* (which respects the
  filter, so "pasta" → Select all works). A bar at the bottom moves them to a
  category, makes them staples (or standard again), or retires them. Every
  bulk change has *Undo*.
- **Move to…** shows your categories grouped by section, in tree order, and
  the button says exactly what will happen ("Move 4 to Pasta").
- **Sections stay together.** Categories are now ordered by section first
  everywhere (Manage, Stock, Lets Cook, the recipe editor), so a new carb
  category sits with the carbs, not at the bottom. Your existing order within
  each section is kept.
- **Reorder on the tree.** Manage → Categories has *Reorder* on each section:
  drag a category by its grip (or use the arrow keys) within that section. It
  saves as you drop. The *Order* number field is gone. To move a category to
  another section, open it and change its section; it joins the end.
- Category pickers group their options by section.
- Ingredient lists sort the same way regardless of capitals ("baked beans"
  now sits with the Bs).
- Includes a small database update that renumbers category order within each
  section. It runs automatically.

## 0.29.9
- Removed the viewport diagnostic from 0.29.7 now that the bottom-bar bug is
  fixed. `?vp=1` no longer does anything.

## 0.29.8
- **Fix: the bottom bar slipping behind Chrome's address bar on Lets Cook.**
  The cause was an ingredient with a long name and a note: its chip was wider
  than the phone, so the whole page became slightly wider than the screen.
  Chrome on Android then laid the page out about 29px taller than the
  visible area, and the bar sank behind the address bar. Chips now fit the
  row, and long names and notes end in "…" (long-press shows the full text).
  The page also clips anything wider than the screen, so it can't happen
  again from elsewhere.

## 0.29.7
- Diagnostic: a viewport readout for chasing a Chrome-on-Android layout bug.
  It's off by default. Add `?vp=1` to any page to switch it on and `?vp=0`
  to switch it off. Nothing else changes.

## 0.29.6
- **Fix: the bottom bar could slip behind Chrome's address bar on Lets Cook**
  (Android, address bar at the bottom). The wizard steps sized themselves to
  the *dynamic* screen height, which changes as Chrome's bar slides in and
  out. They now use the stable height, so the bar and *Continue* stay put.

## 0.29.5
- **Categories as a tree.** Manage → Categories now shows the four fixed
  sections (Protein, Carb, Veg, Other, the lanes in Lets Cook) as coloured
  groups. Your categories branch off each one, so it's clear that Vegetable
  and Herb both sit under Veg. Each category shows how many ingredients it
  has, and each section shows its total.
- **Add a category where it belongs.** The last branch of each section is
  *Add a category*. Type a name and it's added to that section. An empty
  section says so, because its lane in Lets Cook will be empty too.

## 0.29.4
- **Manage lists without buttons.** Ingredients and Equipment are chips,
  grouped as before. Categories and Dietary tags are rows that say something
  useful: a category's section and how many ingredients it has, and the
  people who have each tag (their colours and names). Tap anything to open it.
- **One page per item.** Each opens on its own page with a single *Save*.
  Retire, Reactivate and Delete are in the ⋯ menu. A category with
  ingredients in it has no Delete, and its page says why.
- **Chips for choices.** Staple, Available, a category's section (in its lane
  colour), a tag's type (in its group colour), and who a new tag applies to
  (in each person's colour). These were checkboxes and drop-downs.
- **The app asks before deleting.** Deleting or retiring anything (including
  notes, people and catalogue items) now opens the app's own dialog instead of
  the browser's pop-up.
- The staple pin and the equipment on/off button have gone from the lists.
  Both are a tap away on the item's page.

## 0.29.3
- **Household lives in Manage.** Manage is now two short lists, Kitchen
  (ingredients, categories, equipment) and People (household, dietary
  tags), each with a count. The side menu has one fewer entry.
- **A person, on one page.** Name, colour and dietary tags save together
  with one *Save*. The password is a small fold of its own. *Retire* and
  *Reactivate* are in the ⋯ menu.
- **Dietary tags as chips.** They had been showing as heavy full-width bars
  (a styling bug). Now they're chips, coloured like the Dietary tags page:
  allergies pink, dislikes orange, diets lime. Diets were teal, the same as
  the buttons.
- **Everyone has a colour.** Choose from seven on a person's page. It marks
  them on the recipes they cook, the notes they write (notes now show the
  author's initial), in Household and in the side menu. Nobody's colour
  changes until you pick one.
- **Household list.** Tap a person to open them. Each row shows their
  colour and what recipes will know about them (*5 dislikes · 1 diet*), and
  flags anyone without a password.
- Includes a small database update (a new column), applied automatically.

## 0.29.2
- **Choosing ingredients is shorter.** In-stock items are chips now, like
  the stock page, so most kitchens fit on one or two screens. Picking one
  looks the same as before: solid colour, a tick, a sharp corner.
- **Find an ingredient.** A search box sits beside *Edit stock*. It filters
  your stock and the staples together, opening the staples drawer when one
  matches. Things you've picked stay picked while you search.
- **Stock something without leaving.** If what you search for isn't in
  stock, it's listed under *Not in stock*. Tap it to add it to your stock
  (for the whole household, as on the stock page) and it appears in its
  lane already picked, with *Undo*.
- **Your picks survive a trip to Stock.** *Edit stock* saves what you've
  picked first. On the stock page, *Back to your picks* takes you straight
  back with everything still ticked, minus anything you've removed.
- **Picking nothing reads correctly.** The review said *Staples* when
  nothing was picked. It now says *Anything in stock*, which is what the
  recipe brief has always meant. Only an empty pantry says *Staples only*.

## 0.29.1
- **Take your pick, tidied.** The two recipes are numbered 1 and 2, each
  with its cuisine, time and servings, so they're easier to compare. Each
  has its own *Cook this* button. *Neither one?* shows how many tries are
  left, and opens to the steer box with *Show me two more* right under it.
- **Stock as chips.** What's in stock now wraps as chips, like choosing
  ingredients in the wizard, so far more fits on a screen. Tap an item to
  add or edit its note, and × when you've run out. Search results you could
  add are dashed chips: tap one to add it. Staples show as *✓ staple*.

## 0.29.0 — @kitchen can start a new version
**From a question to a new version in one tap.** When @kitchen's answer
suggests a change big enough to need the recipe rewriting (making it
vegetarian, cooking it in the slow cooker, turning it into a traybake), a
*Make this version N* button appears under the reply. It opens the refine
panel with the change already written in. Nothing is sent until you've
confirmed it, as with any new version.

Small swaps don't get the button: lemon for lime, dried herbs for fresh,
thighs for breasts. Nor do questions about storing, reheating, timing or
technique. Make those as you cook. Answers given before this update never
show the button.

- @kitchen is more dependable: if the quick model sends back an empty answer,
  the main model now answers instead of showing *Try again*.
- Failed attempts in your recipe list can be cleared again with the small ×
  on their row (with *Undo*). They have no recipe page of their own, so this
  is the one row that keeps a button.

**For the self-hosted:** one small database migration (a new column on
notes), applied automatically when the add-on starts. There's a new
`flask eval-kitchen` command that checks @kitchen flags the right answers,
using about ten cheap calls per run.

## 0.28.3
- *Ready to cook?* fits on one phone screen: two request chips instead of
  four (they now sit on one row), and one fewer line of explanation above
  the request box.

## 0.28.2
- **"Ready to cook?" reworked.** Your saved recipes that fit come first, under
  *Already in your recipes*. Below them, one *Make something new* card holds
  the request box and the *Generate recipes* button together, so what you
  ask for and the button that sends it are in the same place. The coloured
  band and the fold-away request box are gone.
- *What are you making?* is now centred like the steps after it, with more
  space between meal type and cuisine.

## 0.28.1
- **The cook wizard keeps its buttons in one place.** Back and Continue now
  sit together at the bottom right of every step, just above the bottom bar,
  and stay there while you scroll a long ingredient list. On *How much time?*
  and *Who's eating?* the choices sit in the middle of the screen.
- **A clearer "Ready to cook?" page.** Your brief is one row of chips (tap
  *Full brief* for the detail). Saved recipes you can cook right now get
  their own coloured section, and the request box folds away under *Nothing
  take your fancy?* The button at the bottom always makes something new.
- **Quieter recipe lists.** The cook's initial is now a small tag at the start
  of each row's details, so titles get the full width.
- Fixed: the ⋯ menu's items now line up.

## 0.28.0 — Petals: a new look throughout
**A design language of its own.** Buttons, chips and cards now share one
shape: rounded, with a single sharp corner that flips when you tap it. The
outline buttons and the coloured stripes down the left of cards, notices and
menus are gone. Where something needs marking, a small coloured "bead" holds
its icon instead.

- **Each place has its colour.** Stock is lime, Recipes orange, Favourites
  pink and Cook the pinwheel, on the home tiles, in the menu and in the
  bottom bar.
- **Wizard choices are chips.** Picking one fills it in the step's colour
  with a tick. Back and Continue are now a small arrow and one wide button.
- **A tidier recipe page.** Favourite sits next to the servings. Print or
  share, Edit recipe and Archive have moved into the ⋯ menu at the top
  right. Edit tags and Edit links are quieter text buttons.
- **New versions start from the trail.** Tap *+ New version* at the end of
  the version trail to refine a recipe. Before anything is sent there's now
  a check: it shows your change, explains that the current version is kept,
  and points you to @kitchen if you only meant to ask a question. The same
  check applies to *Rewrite the method for this many*.
- **Shorter recipe rows.** One line for the title, one for the date, cuisine,
  time and servings. Who cooked it is a coloured initial, and a pair you
  haven't chosen between yet is one *Pick one* row. Archiving from the list
  has gone; archive from the recipe's ⋯ menu instead.
- **Slightly smaller headings and buttons**, so more fits on a phone screen.
  Body text and tap targets are unchanged.

## 0.27.2 — A new look: the pinwheel
- The four-colour pinwheel is now My Kitchen's logo. It appears in the browser
  tab, on the home-screen app icon (with a version cut for Android's adaptive
  icons), next to the name in the menu, on the login screen, on printed
  recipes, and as this add-on's icon and logo.
- A phone that already has My Kitchen on its home screen may keep the old icon
  until you remove and re-add it.

## 0.27.1
- Tidier @kitchen composer. There's now only one button for posting: it reads
  *Add note*, and turns into *Ask @kitchen* (with the pinwheel) as soon as
  your text starts with @kitchen. The *Ask @kitchen instead* shortcut hides
  once you're asking, and comes back if you remove the @kitchen.

## 0.27.0 — Ask @kitchen

**Ask questions about a recipe.** In a recipe's Notes, start what you type with
**@kitchen** (or tap *Ask @kitchen*) and post it. The kitchen replies just
underneath, in the thread: how long to rest it, what to use instead of crème
fraîche, whether it freezes. It knows the recipe, the number of servings
you're viewing it at, what's in stock, and everyone's allergies and dislikes,
so it won't suggest a swap someone can't eat. It only answers questions. To
change the recipe itself, use *Refine*.

Answers usually arrive in a few seconds. A slower one shows "Thinking…" and
appears when it's ready, and if one fails there's a *Try again* button.
Deleting a question removes its answer too. Questions don't appear in the
print / share view.

New add-on options: `limit_questions_per_user_day` (default 20; questions
also count towards the household limit) and `llm_qa_model` (blank uses the
quick, cheap `gemini-3.5-flash-lite`, and falls back to your main model if that
one isn't available). Questions appear on the Usage page as their own type.

## 0.26.0 — Try again, refine, and recipe versions

**Neither of the two? Try again.** The choice screen has a new *Neither — try
again* option. It fetches two more recipes from the same brief and steers them
clearly away from everything you've already passed on. Your special request is
pre-filled, so you can tweak it first. There are three fresh tries per brief
(a new add-on option), and *The previous two* takes you back a round. Rejected
rounds no longer pile up on the Recipes page: a run of tries shows as one entry.

**Refine a recipe.** AI recipes have a new *Not quite right? Refine it* panel:
say what you'd change ("make it spicier", "swap the cream for something
lighter") and you get a revised version. It opens by itself straight after you
pick a recipe. Allergies still always apply. If you've scaled the servings, the
panel can rewrite the whole method for the new number of people.

**Recipe versions.** A refined recipe shows a trail along the top: Original →
"make it spicier" → … Tap any step to see that version. The newest version
replaces the older ones on the Recipes page (marked v2, v3…) and in
suggestions. Earlier versions are kept, along with any favourites and notes
on them.

## 0.25.0 — Special requests and a usage page

**Tell the kitchen what you fancy.** The last step of Lets Cook has a new
optional box: *Anything in mind?* Type a dish, a mood or a style ("a proper
curry, nothing too fiery", "I'm tired, keep it simple") or tap one of the
suggestions, and both recipes are built around it. It never overrides an
allergy or an ingredient you chose to use up. If you name a food someone
dislikes, though, you get it. Recipes made this way show what you asked for.

**New Usage page** (in the menu). It shows how many AI calls the household has
made, the tokens used and an estimated cost: today, this week, this month,
per person, and the most recent calls.

**Daily limits.** By default each person can start 10 recipe generations a day
and the household 40 AI calls a day. Both are new add-on options. The limits
are there to stop anything running away, not to get in the way, and they reset
at midnight. If you start a generation while one of yours is already running
(another tab or device), you're taken back to the one in progress.

## 0.24.0 — Archive and servings

**Archive recipes you don't need to see.** Each row on the Recipes page now
has an archive button. The recipe disappears from Recipes, Favourites and the
cook wizard's suggestions, with an Undo straight afterwards. You can also
archive from a recipe's own page. Nothing is deleted: everything archived is
listed on the new Archive page (linked from Recipes), and Restore brings it
back. Archiving applies to the whole household.

**Scale a recipe to more or fewer people.** On a recipe page, use − and + next
to the ingredients to change the number of servings, and the amounts adjust.
Amounts like "a splash" are left as they are, and quantities in the method
stay at the original serving size. It's only for the current view: nothing is
saved, and the print / share view always uses the recipe's own serving count.

## 0.23.0 — Recipe data export
- The print / share view has a new "Download recipe data (JSON)" link, which saves the recipe (title, intro, ingredients, method, tips and tags) as a file for publishing elsewhere. Household notes and names are not included.

## 0.22.0

**Dietary tags now come in three kinds: Allergy, Dislike and Diet.**

Dislikes are new, and they fix a real problem. If you'd added something like
"Pesto" as a preference, the recipe generator was being told to lean *towards*
it — and the instruction couldn't reach anything that wasn't already in your
stock anyway. A Dislike is now kept out of the whole recipe: ingredients,
optional extras, even serving suggestions.

- **Allergy** — never used, in any form. Overrides everything.
- **Dislike** — a food someone doesn't like. Left out entirely, but an
  ingredient you deliberately choose in the wizard still wins.
- **Diet** — how someone eats generally (vegetarian, gluten-free, nothing too
  spicy). Steers the whole recipe.

**Please check your existing tags.** Everything you'd added as a "preference"
is now filed under **Diet**. Anything that's really a disliked food should be
switched to **Dislike** on Manage → Dietary tags.

Also in this release:
- Choosing a tag type now explains what each one does, with examples.
- You can assign a tag to people as you create it, instead of making a second
  trip to the Household page.
- The "Who's eating?" step shows each person's tags as colour-coded badges, so
  you can see an allergy at a glance.
- The review page lists allergies, dislikes and diets separately.

No database changes in this release.

## 0.21.0 - Smarter recipe filtering

- The recipes search box now filters by **cuisine, meal type, cook and source**
  as well as by name. Start typing and tap a suggestion to add it as a filter —
  stack several to narrow things down, tap one to remove it.
- Works on Favourites too. The old Cook dropdown is gone, folded into the search.

## 0.20.0 - Build a meal around your staples

- You can now pick **staples** when choosing what to use up — handy when you want
  a meal built around the oregano and tomatoes rather than just whatever's fresh.
  They sit in their own section, tucked away until you want them.
- Fixed: staples weren't always being passed to the recipe generator.
- Recipes with notes now show a small speech bubble in your recipes list.

## 0.19.0 - Notes on your recipes

- Leave **notes** on any recipe — how it went, what you changed, whether to make
  it again. Notes show who wrote them and when, oldest first, and everyone in the
  household sees them.
- Cooked it more than once? Add another note. Your own notes can be deleted.
- Notes don't appear on the print / share view, so a printed recipe stays clean.

## 0.18.2 - Little fixes to share page

- Added border around timer pills for better visibility
- Fixed double-line closing render
- Improved overlap behaviour on long pages (now constrained to sections)

## 0.18.1 - Print / share polish

- The share view is now presented as **Print / share this recipe**, with a
  printer icon — printing or saving to PDF is the reliable way to send a recipe
  to someone.
- Added a short hint on the page explaining how to print from a phone.

## 0.18.0 - Share a recipe

- New **Share this recipe** button on every recipe: opens a clean, chrome-free
  version of the recipe with no navigation bars, so a scrolling screenshot
  captures the whole thing uninterrupted.
- The same page prints (or saves to PDF) properly on a light background.

## 0.17.1 - Tidier cuisine choices
- Condensed the cuisine list into clearer groups, so more recipes get a fitting tag.
- Cuisine and meal type now shown as compact chips rather than a long stacked list.

## 0.17.0 - Richer cuisines & smarter recipe variety
- Expanded the cuisine choices: added French, Middle Eastern, Indian, Thai, Chinese and Mexican, and split the old catch-all "Asian" into its distinct cuisines.
- Creative variety is now tailored to the meal type. Desserts and baking draw on sweet-leaning ideas rather than savoury ones, and sauces are left to their own devices.
- Regional flavour nudges no longer pull against a cuisine you've specifically chosen.
- When no cuisine is chosen, generations now vary between a creative nudge and a completely free hand for more variety across recipes.
- Sharpened how "Sauce or dressing" is interpreted, so you get the sauce itself rather than a dish built around one.

## 0.16.2 - Fixes

- Fixed recipe display for ingredients without specified unit

- Adjusted 'baking' meal type generations to actually result in the craft, not just the technique.

## 0.16.1 - made recipe editing orderable

- Ingredients, prep, cook, tips sections now reoderable within their sections

## 0.16.0 - Much more intuitive stock management

- Shared search bar to filter existing stock and add from catalogue.

- Clear distinction of staples showing up in search

- Management of staples separated in the manage route

## 0.15.1 - Polka hero

- Little styling update on home page and generating spinner

## 0.15.0 - Quite a nice little improvement to user experience

- Making a shift from 'functional' to 'intuitive'

## 0.14.1 - Fixed llm leaning too heavily on "To-buy"

- Prevented llm generated recipes bbeing based around a to_buy not-in-stock ingredient,
instead guided the llm to use as 'optional extras' i.e garnish, flavour enhancers and to never build a
meal around an item not in stock

- Rephrased "You may need to-buy" -> "Optional Extra" for clarity

## 0.14.0 — Recipe suggestions at "Lets cook"

- The review step now shows saved recipes you can cook **right now** that fit
  your brief, as tappable cards — before offering to generate a new one. A
  deterministic, no-AI query over your linked recipe bank (the keystone payoff).
- Recipes carry a quick/relaxed **time badge**: AI recipes inherit it from the
  cook; user recipes set it on the create/edit form.
- The cuisine step's "Surprise me" now reads **Any** (same behaviour).

## 0.13.0
- Filter the recipes list by source (AI generated / created by hand).
- Recipes are now colour-dotted by origin across the recipes list, favourites,
  and the recipe page — a playful AI pinwheel vs a solid dot for your own.

## 0.12.0
- Recipes now carry meal-type and cuisine tags, editable inline on the recipe
  page (cuisine shown only for cuisine-bearing meal types).
- AI recipes are tagged automatically from the wizard choices; created recipes
  can be tagged on the create/edit form. Both tags are optional.
- Edit your own created recipes from a button on the recipe page.

## 0.11.0
- Recipe pages now show which catalogue ingredient each line is linked to, as a
  small tag beside it — and you can change those links. Tap "Edit links" on the
  Ingredients section to re-link a line to a different ingredient, unlink one,
  or add a brand-new ingredient to your catalogue and link it in one step.
- Works on every recipe, including ones generated before now.
- Your corrections are shared across the household and stick — nothing is
  re-linked automatically behind your back.
- No schema change, and the generation prompt is unchanged.

## 0.10.0
- Groundwork for "what can I cook now?" suggestions: every new recipe's
  ingredients are now linked to the shared ingredient catalogue behind the
  scenes. No visible change — recipe pages and the generation prompt are exactly
  as before.
- Applied as a fresh rebuild onto the new, larger ingredient catalogue: saved
  recipes, favourites and history are cleared, and a new login password is
  generated (shown in the add-on log; set your own with `flask set-password`).
  Back up /data first if you want a copy of the old data.
- Additive schema: a new `recipe_ingredients` table plus provenance fields on
  recipes (source / meal type / author). The generation prompt is unchanged.

## 0.9.0
- Recipe generation now runs in the background. Generating no longer holds the
  page open for the whole wait: the "Lets Cook" flow starts the job and shows a
  "cooking up your recipes…" page that updates itself and jumps to your two
  recipes the moment they're ready.
- Fixes generations timing out when cooking remotely (over the Nabu Casa cloud
  link) — the long wait no longer runs through the proxy in one request.
- A double-tap on "Generate recipes" now resumes the same wait instead of
  starting a second generation.
- If a generation gets stuck or takes too long, the page shows a clear message
  and a way to try again, rather than hanging.
- Additive migration: new nullable `generations.status` column; existing
  recipes and history are unaffected. The generation prompt is unchanged.

## 0.8.0
- Add a "meal type" selector to the Lets Cook wizard (Breakfast, Lunch, Dinner,
  Snack, Side dish, Dessert, Baking, Sauce or dressing). It sits on the cuisine
  step; the non-cuisine types (Dessert/Baking/Sauce or dressing) hide and omit cuisine.
- Meal type is a soft steer in the generation brief (Dinner stays the default and
  changes nothing) and is recorded on each generation.
- Additive migration: new nullable `generations.meal_type` column; existing rows unaffected.

## 0.7.4
- dummy version bump to test if data persists

## 0.7.3
- sidebar no longer requires user to be admin

## 0.7.2 
- Csrf fix

## 0.7.1
- Ingress and path handling

## 0.7.0
- Initial Home Assistant add-on packaging (pass 7b).
- Reuses the standalone container recipe; app fetched from `main` at build.
- Add-on options → env (LLM provider/model/key, temperature, max-tokens,
  recent-titles N, timezone, gunicorn sizing).
- SECRET_KEY generated once and persisted to /data (stable across restarts).
- First-run auto-seed: starter catalogue + one user with a generated password
  printed to the add-on log.
- SQLite DB persists in HA's /data (captured by HA backups).

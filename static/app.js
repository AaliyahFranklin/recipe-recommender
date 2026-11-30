

// ---------- Grab the page elements we'll use ($ at the start of a name = a jQuery object) ----------
const $form = $("#ingredient-form");
const $input = $("#ingredients");
const $findButton = $("#find-btn");
const $statusLine = $("#status");
const $results = $("#results");
const $favStatus = $("#fav-status");
const $favoritesList = $("#favorites-list");
const $toast = $("#toast");

const EMPTY_FAVORITES = "No favorites yet. Save a recipe from the Suggestions tab.";

// ---------- Small helpers ----------

// Calls the server with $.ajax and returns the JSON it sends back.
// If the server answers with an error, throw an Error holding the server's message.
function api(url, method = "GET", body = null) {
  return $.ajax({
    url: url,
    method: method,
    contentType: "application/json",
    data: body === null ? undefined : JSON.stringify(body),
    dataType: "json",
  }).catch((xhr) => {
    throw new Error((xhr.responseJSON && xhr.responseJSON.error) || "Something went wrong.");
  });
}

// The small message that pops up at the bottom of the screen
let toastTimer;
function showToast(message) {
  $toast.text(message).addClass("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $toast.removeClass("show"), 2500);
}

// A line of text under the form. isError makes it red.
function setStatus($element, message, isError = false) {
  $element.text(message).toggleClass("error", isError);
}

// ---------- Tabs ----------
function showTab(name) {
  $(".tab").each(function () {
    const isActive = $(this).data("tab") === name;
    $(this).toggleClass("active", isActive).attr("aria-pressed", isActive);
  });
  $("#suggestions").prop("hidden", name !== "suggestions");
  $("#favorites").prop("hidden", name !== "favorites");
  if (name === "favorites") loadFavorites(); // fetch fresh data each time you open it
}

$(".tab").on("click", function () {
  showTab($(this).data("tab"));
});

// ---------- Cards ----------

// The part shared by both kinds of card: title, ingredients, steps
function makeCard(recipe) {
  const $card = $("<article>").addClass("card");
  $card.append($("<h3>").text(recipe.title));
  $card.append($("<p>").addClass("ingredients").text("Ingredients: " + recipe.ingredients.join(", ")));
  const $steps = $("<ol>");
  recipe.steps.forEach((step) => $steps.append($("<li>").text(step)));
  return $card.append($steps);
}

// A suggestion card gets a Save button (Create)
function makeSuggestionCard(recipe) {
  const $card = makeCard(recipe);
  const $saveButton = $("<button>").addClass("primary").text("Save");

  $saveButton.on("click", async () => {
    $saveButton.prop("disabled", true);
    try {
      await api("/api/favorites", "POST", recipe);
      $saveButton.text("Saved");
      showToast("Saved to favorites.");
    } catch (error) {
      $saveButton.prop("disabled", false);
      showToast(error.message);
    }
  });

  return $card.append($saveButton);
}

// A favorite card gets a note box (Update) and a Delete button (Delete)
function makeFavoriteCard(recipe) {
  const $card = makeCard(recipe);

  const $note = $("<textarea>")
    .addClass("note")
    .val(recipe.note)
    .attr({
      placeholder: "Add a note, like what to change next time",
      maxlength: 500,
      "aria-label": "Note for " + recipe.title,
    });

  const $saveNoteButton = $("<button>").addClass("primary").text("Save note");
  $saveNoteButton.on("click", async () => {
    try {
      await api("/api/favorites/" + recipe.id, "PUT", { note: $note.val() });
      showToast("Note saved.");
    } catch (error) {
      showToast(error.message);
    }
  });

  const $deleteButton = $("<button>").addClass("secondary").text("Delete");
  $deleteButton.on("click", async () => {
    try {
      await api("/api/favorites/" + recipe.id, "DELETE");
      $card.remove();
      showToast("Deleted.");
      if ($favoritesList.children().length === 0) setStatus($favStatus, EMPTY_FAVORITES);
    } catch (error) {
      showToast(error.message);
    }
  });

  const $buttons = $("<div>").addClass("buttons").append($saveNoteButton, $deleteButton);
  return $card.append($note, $buttons);
}

// ---------- Favorites tab (Read) ----------
async function loadFavorites() {
  setStatus($favStatus, "Loading your favorites...");
  try {
    const data = await api("/api/favorites");
    $favoritesList.empty();
    data.result.forEach((recipe) => $favoritesList.append(makeFavoriteCard(recipe)));
    setStatus($favStatus, data.result.length ? "" : EMPTY_FAVORITES);
  } catch (error) {
    setStatus($favStatus, error.message, true);
  }
}

// ---------- Suggestions form ----------
$form.on("submit", async function (event) {
  event.preventDefault(); // stops the browser from reloading the page

  // "eggs, spinach," -> ["eggs", "spinach"]
  const ingredients = $input
    .val()
    .split(",")
    .map((item) => item.trim())
    .filter((item) => item !== "");

  if (ingredients.length === 0) {
    setStatus($statusLine, "Type at least one ingredient. Separate them with commas.", true);
    return;
  }

  $findButton.prop("disabled", true); // no double clicks while we wait
  $results.empty(); // clear old cards
  setStatus($statusLine, "Finding recipes...");

  try {
    const data = await api("/api/recipes", "POST", { items: ingredients });
    data.result.forEach((recipe) => $results.append(makeSuggestionCard(recipe)));
    setStatus($statusLine, "");
  } catch (error) {
    setStatus($statusLine, error.message, true);
  }

  $findButton.prop("disabled", false);
});
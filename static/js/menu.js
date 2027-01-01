/* ═══════════════════════════════════════════
   WEEKLY MENU PAGE JAVASCRIPT
═══════════════════════════════════════════ */
const byId = (id) => document.getElementById(id);

function closeDialog(button) {
  button.closest('dialog').close();
}

// ── EDIT A MEAL
function openMeal(button) {
  const { day, meal, items } = button.dataset;
  const chosen = items.split(',');
  byId('mealTitle').textContent = `${day} ${meal.toLowerCase()}`;
  byId('mealDay').value = day;
  byId('mealName').value = meal;
  document.querySelectorAll('#mealDialog [name=item_id]').forEach((box) => {
    box.checked = chosen.includes(box.value);
  });
  byId('mealDialog').showModal();
}

// ── ADD OR EDIT A FOOD ITEM (without a button it adds a new one)
function openItem(button) {
  const { id, name = '', unit = 'g', amount = '' } = button ? button.dataset : {};
  const form = byId('itemForm');
  form.action = id ? form.dataset.update.replace(/0$/, id) : form.dataset.add;
  byId('itemTitle').textContent = id ? `Edit ${name}` : 'Add food item';
  byId('itemNote').textContent = id
    ? 'The change applies to every meal that uses it.'
    : 'After adding it, choose the meals it is served at.';
  byId('itemName').value = name;
  byId('itemUnit').value = unit;
  byId('itemAmount').value = amount;
  updateAmountLimit();
  byId('itemDialog').showModal();
}

function updateAmountLimit() {
  byId('itemAmount').max = byId('itemUnit').selectedOptions[0].dataset.max;
}

// ── DELETE A FOOD ITEM
function openDelete(button) {
  const { id, name, used } = button.dataset;
  const inUse = Number(used) > 0;
  const form = byId('deleteForm');
  form.action = form.dataset.delete.replace(/0$/, id);
  byId('deleteTitle').textContent = `Delete ${name}?`;
  byId('deleteNote').textContent = inUse
    ? `${name} is used in ${used} meal(s). Take it off those meals first, then delete it.`
    : 'This cannot be undone.';
  byId('deleteButton').hidden = inUse;
  byId('deleteDialog').showModal();
}

document.querySelectorAll('.menu-dialog').forEach((dialog) => {
  // Click outside the panel closes it
  dialog.addEventListener('mousedown', (e) => {
    if (e.target === dialog) dialog.close();
  });
  // Show progress and stop a second click from saving twice
  dialog.querySelector('form').addEventListener('submit', (e) => {
    const button = e.target.querySelector('[type=submit]');
    button.disabled = true;
    button.textContent = 'Saving…';
  });
});

/* ═══════════════════════════════════════════
   STUDENTS PAGE JAVASCRIPT
═══════════════════════════════════════════ */

// ── ADD MODAL
function openAddModal() {
  openPanel('addModal', '[name=name]');
}

// ── EDIT MODAL
function openEditModal(button) {
  const { id, name, room, dept } = button.dataset;
  document.getElementById('editName').value = name;
  document.getElementById('editRoom').value = room;

  // Set department dropdown. Add the student's department if it is not listed,
  // otherwise saving would silently change it to the first option.
  const deptSelect = document.getElementById('editDept');
  if (![...deptSelect.options].some(opt => opt.value === dept)) {
    deptSelect.add(new Option(dept, dept));
  }
  deptSelect.value = dept;

  // Set form action URL
  document.getElementById('editForm').action = `/students/update/${id}`;

  openPanel('editModal', '[name=name]');
}

// ── DELETE MODAL
function confirmDelete(button) {
  const { id, name } = button.dataset;
  document.getElementById('deleteDesc').textContent =
    `Are you sure you want to delete "${name}"? This cannot be undone.`;
  document.getElementById('deleteForm').action = `/students/delete/${id}`;
  openPanel('deleteModal', '.btn-ghost');  // Cancel, so Enter does not delete
}

// ── SEARCH & FILTER
const showStudents = document.querySelector('.student-row') && addPager(document.getElementById('studentsTable'));

function filterStudents() {
  if (!showStudents) return;
  const search = document.getElementById('searchInput').value.trim().toLowerCase();
  const dept   = document.getElementById('deptFilter').value.toLowerCase();

  const found = showStudents(({ dataset }) =>
    (!search || dataset.name.includes(search) || dataset.room.includes(search) || dataset.dept.includes(search))
    && (!dept || dataset.dept === dept));
  document.getElementById('countLabel').textContent = `${found} student${found === 1 ? '' : 's'} found`;
}

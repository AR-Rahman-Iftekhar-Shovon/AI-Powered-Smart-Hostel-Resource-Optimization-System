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
function filterStudents() {
  const search = document.getElementById('searchInput').value.trim().toLowerCase();
  const dept   = document.getElementById('deptFilter').value.toLowerCase();
  const rows   = document.querySelectorAll('.student-row');
  let visible  = 0;

  rows.forEach(row => {
    const name  = row.dataset.name;
    const room  = row.dataset.room;
    const rdept = row.dataset.dept;

    const matchSearch = !search || name.includes(search) || room.includes(search) || rdept.includes(search);
    const matchDept   = !dept   || rdept === dept;

    if (matchSearch && matchDept) {
      row.style.display = '';
      visible++;
    } else {
      row.style.display = 'none';
    }
  });

  document.getElementById('studentNone').hidden = visible > 0 || !rows.length;
  const label = document.getElementById('countLabel');
  if (label) label.textContent = `Showing ${visible} student(s)`;
}

/* ═══════════════════════════════════════════
   STUDENTS PAGE JAVASCRIPT
═══════════════════════════════════════════ */

// ── ADD MODAL
function openAddModal() {
  document.getElementById('addModal').classList.add('open');
  document.getElementById('addModalOverlay').classList.add('show');
}
function closeAddModal() {
  document.getElementById('addModal').classList.remove('open');
  document.getElementById('addModalOverlay').classList.remove('show');
}

// ── EDIT MODAL
function openEditModal(id, name, roll, dept, room) {
  document.getElementById('editName').value = name;
  document.getElementById('editRoll').value = roll;
  document.getElementById('editRoom').value = room;

  // Set department dropdown
  const deptSelect = document.getElementById('editDept');
  for (let opt of deptSelect.options) {
    if (opt.value === dept) { opt.selected = true; break; }
  }

  // Set form action URL
  document.getElementById('editForm').action = `/students/update/${id}`;

  document.getElementById('editModal').classList.add('open');
  document.getElementById('editModalOverlay').classList.add('show');
}
function closeEditModal() {
  document.getElementById('editModal').classList.remove('open');
  document.getElementById('editModalOverlay').classList.remove('show');
}

// ── DELETE MODAL
function confirmDelete(id, name) {
  document.getElementById('deleteDesc').textContent =
    `Are you sure you want to delete "${name}"? This cannot be undone.`;
  document.getElementById('deleteForm').action = `/students/delete/${id}`;
  document.getElementById('deleteModal').classList.add('open');
  document.getElementById('deleteModalOverlay').classList.add('show');
}
function closeDeleteModal() {
  document.getElementById('deleteModal').classList.remove('open');
  document.getElementById('deleteModalOverlay').classList.remove('show');
}

// ── SEARCH & FILTER
function filterStudents() {
  const search = document.getElementById('searchInput').value.toLowerCase();
  const dept   = document.getElementById('deptFilter').value.toLowerCase();
  const rows   = document.querySelectorAll('.student-row');
  let visible  = 0;

  rows.forEach(row => {
    const name  = row.dataset.name;
    const roll  = row.dataset.roll;
    const rdept = row.dataset.dept;

    const matchSearch = !search || name.includes(search) || roll.includes(search) || rdept.includes(search);
    const matchDept   = !dept   || rdept.includes(dept);

    if (matchSearch && matchDept) {
      row.style.display = '';
      visible++;
    } else {
      row.style.display = 'none';
    }
  });

  const label = document.getElementById('countLabel');
  if (label) label.textContent = `Showing ${visible} student(s)`;
}

// ── Close modals on Escape key
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    closeAddModal();
    closeEditModal();
    closeDeleteModal();
  }
});
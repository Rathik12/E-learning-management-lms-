// Small progressive enhancement: prevent accidental double submission.
document.addEventListener('submit', function (event) {
  const form = event.target;
  if (!(form instanceof HTMLFormElement)) return;
  const submit = form.querySelector('button[type="submit"]');
  if (submit && !form.dataset.submitting) {
    form.dataset.submitting = 'true';
    submit.disabled = true;
    submit.setAttribute('aria-busy', 'true');
  }
});

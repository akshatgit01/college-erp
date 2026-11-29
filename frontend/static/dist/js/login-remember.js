// Remember-me state persistence for the login form (moved out of the template).
document.addEventListener('DOMContentLoaded', function () {
    var remember = document.getElementById('remember');
    if (!remember) { return; }
    if (localStorage.getItem('rememberMe') === 'true') { remember.checked = true; }
    remember.addEventListener('change', function () { localStorage.setItem('rememberMe', this.checked); });
    remember.addEventListener('mouseenter', function () { this.title = 'Keep me logged in for 30 days'; });
});

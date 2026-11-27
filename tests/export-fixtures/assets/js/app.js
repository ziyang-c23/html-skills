// The two sequences below must not end or re-open the inline script once inlined.
var closer = "</script>", opener = "<!-- <script>";
window.APP_LOADED = (window.APP_LOADED || 0) + 1;

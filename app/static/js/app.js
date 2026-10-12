/* =========================================================
   EASY WAY EDUCATION CENTER
   APP JAVASCRIPT
========================================================= */


/* =========================================================
   PASSWORD SHOW / HIDE
========================================================= */

document.addEventListener("DOMContentLoaded", function () {

    const passwordToggles = document.querySelectorAll(
        ".student-password-toggle"
    );

    passwordToggles.forEach(function (button) {

        button.addEventListener("click", function () {

            const targetId = button.getAttribute(
                "data-target"
            );

            const passwordInput = document.getElementById(
                targetId
            );

            const icon = button.querySelector("i");

            if (!passwordInput) {
                return;
            }

            if (passwordInput.type === "password") {

                passwordInput.type = "text";

                if (icon) {
                    icon.classList.remove("fa-eye");
                    icon.classList.add("fa-eye-slash");
                }

                button.setAttribute(
                    "aria-label",
                    "Hide password"
                );

            } else {

                passwordInput.type = "password";

                if (icon) {
                    icon.classList.remove("fa-eye-slash");
                    icon.classList.add("fa-eye");
                }

                button.setAttribute(
                    "aria-label",
                    "Show password"
                );

            }

        });

    });


    /* =========================================================
       LIVE CLASS AUTOMATIC STATUS
    ========================================================= */

    const liveClassElements = document.querySelectorAll(
        ".student-course-live-status"
    );


    liveClassElements.forEach(function (element) {

        const startTime = element.getAttribute(
            "data-start"
        );

        const endTime = element.getAttribute(
            "data-end"
        );

        const serverNowTime = element.getAttribute(
            "data-server-now"
        );


        /*
         * Make sure all required time information exists.
         */

        if (
            !startTime ||
            !endTime ||
            !serverNowTime
        ) {
            return;
        }


        const start = new Date(startTime);
        const end = new Date(endTime);
        const serverNow = new Date(serverNowTime);


        /*
         * Calculate the difference between Django's
         * server time and the browser's current time.
         */

        const browserNow = new Date();

        const timeDifference =
            serverNow.getTime() -
            browserNow.getTime();


        /*
         * Return the current server-adjusted time.
         */

        function getServerTime() {

            return new Date(
                new Date().getTime() +
                timeDifference
            );

        }


        /* =====================================================
           UPDATE LIVE CLASS
        ====================================================== */

        function updateLiveClass() {

            const now = getServerTime();


            /* =================================================
               CLASS HAS ENDED
            ================================================= */

            if (now >= end) {

                element.style.display = "none";

                return;

            }


            /* =================================================
               CLASS IS CURRENTLY LIVE
            ================================================= */

            if (
                now >= start &&
                now < end
            ) {

                element.style.display = "";

                return;

            }


            /* =================================================
               CLASS IS UPCOMING
            ================================================= */

            if (now < start) {

                element.style.display = "";

                return;

            }

        }


        /*
         * Run immediately when the page loads.
         */

        updateLiveClass();


        /*
         * Check the class status every second.
         */

        const timer = setInterval(function () {

            updateLiveClass();


            /*
             * Stop the timer once the class has ended.
             */

            if (getServerTime() >= end) {

                clearInterval(timer);

            }

        }, 1000);

    });

});


// =========================================================
// TEacher PASSWORD SHOW / HIDE
// =========================================================

document.addEventListener('DOMContentLoaded', function () {

    const passwordInput = document.querySelector(
        '.teacher-password-input'
    );

    const passwordToggle = document.getElementById(
        'teacherPasswordToggle'
    );

    if (!passwordInput || !passwordToggle) {
        return;
    }

    passwordToggle.addEventListener('click', function () {

        const icon = passwordToggle.querySelector('i');

        if (passwordInput.type === 'password') {

            passwordInput.type = 'text';

            icon.classList.remove('fa-eye');
            icon.classList.add('fa-eye-slash');

            passwordToggle.setAttribute(
                'aria-label',
                'Hide password'
            );

            passwordToggle.setAttribute(
                'title',
                'Hide password'
            );

        } else {

            passwordInput.type = 'password';

            icon.classList.remove('fa-eye-slash');
            icon.classList.add('fa-eye');

            passwordToggle.setAttribute(
                'aria-label',
                'Show password'
            );

            passwordToggle.setAttribute(
                'title',
                'Show password'
            );

        }

    });

});


// =========================================================
// NOTIFICATION CLOSE
// =========================================================

function closeNotification(notificationId) {

    const notification = document.getElementById(
        "notification-" + notificationId
    );

    if (!notification) {
        return;
    }


    /*
     * Hide the notification immediately.
     */

    notification.style.display = "none";


    /*
     * Get Django CSRF token.
     */

    const csrfToken = getCookie("csrftoken");


    /*
     * Mark notification as read.
     */

    fetch(
        "/notifications/" +
        notificationId +
        "/read/",
        {
            method: "POST",

            headers: {
                "X-CSRFToken": csrfToken,
                "X-Requested-With": "XMLHttpRequest"
            }
        }
    )
    .then(function (response) {

        if (!response.ok) {

            /*
             * If the server fails,
             * show the notification again.
             */

            notification.style.display = "";

            return;
        }

        return response.json();

    })
    .then(function (data) {

        if (
            data &&
            data.success === false
        ) {

            notification.style.display = "";

        }

    })
    .catch(function () {

        /*
         * If there is a connection/server error,
         * show the notification again.
         */

        notification.style.display = "";

    });

}


// =========================================================
// GET DJANGO CSRF COOKIE
// =========================================================

function getCookie(name) {

    let cookieValue = null;

    if (document.cookie && document.cookie !== "") {

        const cookies = document.cookie.split(";");

        for (
            let i = 0;
            i < cookies.length;
            i++
        ) {

            const cookie = cookies[i].trim();


            if (
                cookie.substring(
                    0,
                    name.length + 1
                ) ===
                (name + "=")
            ) {

                cookieValue = decodeURIComponent(
                    cookie.substring(
                        name.length + 1
                    )
                );

                break;
            }

        }

    }

    return cookieValue;
}


// =========================================================
// PUBLIC NOTIFICATION CLOSE
// =========================================================

function closePublicNotification(notificationId) {

    const notification = document.getElementById(
        "public-notification-" + notificationId
    );

    if (!notification) {
        return;
    }

    // Hide immediately
    notification.style.display = "none";

    // Remember that this browser closed the notification
    localStorage.setItem(
        "publicNotificationClosed_" + notificationId,
        "true"
    );
}


// =========================================================
// HIDE PREVIOUSLY CLOSED PUBLIC NOTIFICATIONS
// =========================================================

document.addEventListener("DOMContentLoaded", function () {

    const publicNotifications = document.querySelectorAll(
        ".public-notification"
    );

    publicNotifications.forEach(function (notification) {

        const notificationId = notification.getAttribute(
            "data-notification-id"
        );

        if (!notificationId) {
            return;
        }

        const isClosed = localStorage.getItem(
            "publicNotificationClosed_" + notificationId
        );

        if (isClosed === "true") {

            notification.style.display = "none";

        }

    });

});
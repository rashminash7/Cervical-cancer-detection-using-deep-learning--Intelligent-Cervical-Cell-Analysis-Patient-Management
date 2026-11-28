document.addEventListener("DOMContentLoaded", () => {

    // ======================================================
    // Animated Counters
    // ======================================================

    const counters = document.querySelectorAll(".metric h3");

    counters.forEach(counter => {

        const targetText = counter.innerText;

        const target = parseInt(targetText);

        if (isNaN(target)) {
            return;
        }

        let count = 0;

        const speed = target / 50;

        const update = () => {

            count += speed;

            if (count < target) {

                counter.innerText =
                    Math.ceil(count) + "%";

                requestAnimationFrame(update);

            } else {

                counter.innerText = targetText;

            }

        };

        update();

    });


    // ======================================================
    // Back To Top Button
    // ======================================================

    const topBtn =
        document.getElementById("topBtn");

    if (topBtn) {

        window.addEventListener("scroll", () => {

            if (
                document.body.scrollTop > 300 ||
                document.documentElement.scrollTop > 300
            ) {

                topBtn.style.display = "block";

            } else {

                topBtn.style.display = "none";

            }

        });

        topBtn.addEventListener("click", () => {

            window.scrollTo({

                top: 0,

                behavior: "smooth"

            });

        });

    }


    // ======================================================
    // Page Loader
    // ======================================================

    const loader =
        document.getElementById("loader");

    if (loader) {

        window.addEventListener("load", () => {

            loader.style.display = "none";

        });

    }

});


// ==========================================================
// Password Visibility
// ==========================================================

function togglePassword() {

    const password =
        document.getElementById("password");

    const eye =
        document.getElementById("eyeIcon");

    if (!password || !eye) {
        return;
    }

    if (password.type === "password") {

        password.type = "text";

        eye.classList.remove("fa-eye");

        eye.classList.add("fa-eye-slash");

    } else {

        password.type = "password";

        eye.classList.remove("fa-eye-slash");

        eye.classList.add("fa-eye");

    }

}
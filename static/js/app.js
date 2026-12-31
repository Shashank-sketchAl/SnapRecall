

        const modal = document.getElementById("imageModal");
        const modalImage = document.getElementById("modalImage");
        const modalCaption = document.getElementById("modalCaption");
        const closeButton = document.getElementById("modalClose");

        let previouslyFocusedElement = null;


        function openImagePreview(image) {

            previouslyFocusedElement = document.activeElement;

            modalImage.src = image.src;
            modalImage.alt = image.alt;

            modalCaption.textContent = image.alt;

            modal.hidden = false;

            document.body.classList.add("modal-open");

            closeButton.focus();
        }


        function closeImagePreview() {

            if (modal.hidden) {
                return;
            }

            modal.hidden = true;

            modalImage.src = "";
            modalCaption.textContent = "";

            document.body.classList.remove("modal-open");

            if (previouslyFocusedElement) {
                previouslyFocusedElement.focus();
            }

        }


        document.querySelectorAll(".gallery-image").forEach(image => {

            image.addEventListener("click", () => {
                openImagePreview(image);
            });

            image.addEventListener("keydown", event => {

                if (event.key === "Enter" || event.key === " ") {

                    event.preventDefault();

                    openImagePreview(image);

                }

            });

        });


        closeButton.addEventListener("click", closeImagePreview);


        modal.addEventListener("click", event => {

            if (event.target === modal) {
                closeImagePreview();
            }

        });


        document.addEventListener("keydown", event => {

            if (event.key === "Escape" && !modal.hidden) {
                closeImagePreview();
            }

        });

    
document.querySelectorAll(".delete-form").forEach(form => {
    form.addEventListener("submit", event => {
        if (!confirm("Are you sure you want to delete this screenshot?")) {
            event.preventDefault();
        }
    });
});

document.addEventListener("click", async (e) => {
    if (e.target.classList.contains("like-btn")) {

        const postId = e.target.dataset.postId;

        // Make request
        const res = await fetch(`/toggle_like/${postId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" }
        });

        // If not logged in → handle without trying to parse JSON
        if (res.status === 403) {
            alert("You must be logged in to like posts.");
            return;
        }

        const data = await res.json();

        if (!data.success) {
            alert("An error occurred while liking the post.");
            return;
        }

        // Update count
        const countSpan = e.target.closest(".like-container").querySelector(".like-count");
        countSpan.textContent = data.likes;

        // Update icon
        if (data.liked) {
            e.target.classList.add("liked");
        } else {
            e.target.classList.remove("liked");
        }
    }
});

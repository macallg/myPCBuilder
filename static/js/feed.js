
document.addEventListener("click", async (e) => {

    if (e.target.classList.contains("like-btn")) {

        const btn = e.target;
        const postId = btn.dataset.postId;

        if (btn.dataset.busy === "1") return;
        btn.dataset.busy = "1";

        const res = await fetch(`/toggle_like/${postId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" }
        });

        if (res.status === 403) {
            alert("You must be logged in to like posts.");
            btn.dataset.busy = "0";
            return;
        }

        const data = await res.json();

        if (!data.success) {
            alert("Error toggling like.");
            btn.dataset.busy = "0";
            return;
        }

        const countSpan = btn.closest(".like-container").querySelector(".like-count");
        countSpan.textContent = data.likes;

        btn.classList.toggle("liked", data.liked);

        setTimeout(() => btn.dataset.busy = "0", 400);
    }

    if (e.target.classList.contains("comment-btn")) {
        const btn = e.target;
        const postId = btn.dataset.postId;

        // prevent rapid toggling
        if (btn.dataset.busy === "1") return;
        btn.dataset.busy = "1";

        const box = document.getElementById(`comments-${postId}`);

        if (box.style.display === "none") {
            box.style.display = "block";
            loadComments(postId);
        } else {
            box.style.display = "none";
        }


        setTimeout(() => btn.dataset.busy = "0", 300);
    }

    if (e.target.classList.contains("submit-comment")) {

        const btn = e.target;
        const postId = btn.dataset.postId;

        // 3-second anti-spam cooldown
        if (btn.dataset.busy === "1") return;
        btn.dataset.busy = "1";

        const textarea = document.querySelector(`textarea[data-post-id="${postId}"]`);
        const content = textarea.value.trim();

        if (!content) {
            btn.dataset.busy = "0";
            return;
        }

        const res = await fetch(`/add_comment/${postId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ content })
        });

        if (res.status === 403) {
            alert("You must be logged in.");
            btn.dataset.busy = "0";
            return;
        }

        const data = await res.json();
        
        // update comment count text
        const countSpan = document.querySelector(
            `.comment-btn[data-post-id="${postId}"]`
        ).parentElement.querySelector(".comment-count");
        
        countSpan.textContent = data.comments;
        
        textarea.value = "";
        loadComments(postId);
        
        // unlock after 3 seconds
        setTimeout(() => btn.dataset.busy = "0", 3000);
    }
});

async function loadComments(postId) {
    const res = await fetch(`/get_comments/${postId}`);
    const comments = await res.json();
    const list = document.querySelector(`#comments-${postId} .comments-list`);
    const feedContainer = document.getElementById("feed-container");
    const currentUser = feedContainer.dataset.username;
    const isAdmin = feedContainer.dataset.admin;

    
    list.innerHTML = "";
    if (comments.length === 0) {
        const div = document.createElement("div");
        div.classList.add("comment");
        div.innerHTML = `<span class = 'no_comment'>No comments yet, registered users can comment their thoughts under any feed post!</span>`;
        list.appendChild(div);
    }
    else {
        comments.forEach(c => {
        const div = document.createElement("div");
        div.classList.add("comment");

        const deleteBtn = (c.username === currentUser || isAdmin == true)
            ? `<button class="delete-comment" data-comment-id="${c.id}">✖</button>` : "";


        div.innerHTML = `<div class="comment-text"><span class="username"><strong>${c.username}</strong></span> — ${c.comment_text}
            <br><small>${c.created_at}</small></div>${deleteBtn}`;
        list.appendChild(div);
        });
    }
}

document.addEventListener("click", async (e) => {

    // Delete comment
    if (e.target.classList.contains("delete-comment")) {
        const commentId = e.target.dataset.commentId;

        const res = await fetch(`/delete_comment/${commentId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" }
        });

        if (res.status === 500) {
            console.log(res.status.error);
        }
        
        if (res.status === 403) {
            alert("You can only delete your own comments.");
            return;
        }
        
        const data = await res.json();
        if (data.success) {
            const commentEl = e.target.closest(".comment");
            
            // find post ID from the comments-section container
            const postId = commentEl.closest(".comments-section").id.split("-")[1];
            
            // update the count bubble
            const countSpan = document.querySelector(
                `.comment-btn[data-post-id="${postId}"]`
            ).parentElement.querySelector(".comment-count");
            
            countSpan.textContent = data.count;
            
            // remove comment visually
            commentEl.remove();
        } else {
            alert("Failed to delete comment.");
        }
    }
        
});

document.addEventListener("click", async (e) => {

      if (e.target.classList.contains("copy-build-btn")) {
        const postId = e.target.dataset.postId;

        const res = await fetch(`/copy_build/${postId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({})
        });

        const data = await res.json();

        if (res.status === 403) {
            alert("You must be logged in.");
            return;
        }

        // All 3 slots full - ask user to select overwrite slot
        if (data.require_overwrite) {
            const slot = prompt("All build slots are full.\nEnter slot number (1, 2, or 3) to overwrite:");
            if (!slot || !["1","2","3"].includes(slot.trim())){
                alert("No build overwritten.");
                return;
            }

            const second = await fetch(`/copy_build/${postId}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ overwrite_slot: Number(slot) })
            });

            const d2 = await second.json();

            if (d2.success) {
                var message =  "Build copied into slot %s!";
                alert(message.replace("%s", slot));
            }
            else {
                alert("Copy failed.");
            }
            return;
        }

        if (data.success) {
            alert("Build copied to MyBuilds!");
        } else {
            alert("Failed to copy build.");
        }
    }

    /* DELETE POST */
    if (e.target.classList.contains("delete-post-btn")) {

        if (!confirm("Delete this post?")) return;

        const postId = e.target.dataset.postId;

        const res = await fetch(`/delete_post/${postId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" }
        });

        if (res.status === 403) {
            alert("You do not have permission to delete this post.");
            return;
        }

        const data = await res.json();
        if (data.success) {
            e.target.closest(".feed-post").remove();
        } else {
            alert("Failed to delete post.");
        }
    }

});

import googleapiclient.discovery #to create youtube instance to crawl
import pandas as pd #to save comments as data frame
from flask import Flask, request, render_template, session #for web UI, framework to combine python, html, css
import re #regular expression
from google_auth_oauthlib.flow import InstalledAppFlow #for user authentication

DEVELOPER_KEY = "" #API key
SCOPES = ['https://www.googleapis.com/auth/youtube.force-ssl']

app = Flask(__name__, static_url_path='/static')
app.secret_key = 'your_secret_key'
youtube = None

#function to fetch comments
def fetch_video_comments(video_id):
    try:
        global youtube
        api_service_name = "youtube"
        api_version = "v3"
        pageToken = None
        comments = []

        flow = InstalledAppFlow.from_client_secrets_file('client_secret.json', scopes=SCOPES)
        credential = flow.run_local_server()
        youtube = googleapiclient.discovery.build(
            api_service_name, api_version, developerKey=DEVELOPER_KEY, credentials=credential)

        while True:
            request = youtube.commentThreads().list(
                part="snippet",
                videoId=video_id,
                maxResults=100,
                pageToken=pageToken
            )

            response = request.execute()

            for item in response.get('items', []):
                comment = item['snippet']['topLevelComment']['snippet']
                comments.append([
                    item['id'],
                    comment['authorDisplayName'],
                    comment['publishedAt'],
                    comment['updatedAt'],
                    comment['likeCount'],
                    comment['textDisplay']
                ])

            pageToken = response.get('nextPageToken')
            if not pageToken:
                break

        df = pd.DataFrame(comments, columns=['Comment ID','Author', 'Published at', 'Updated at', 'Like Count', 'text'])
        return df

    except Exception as e:
        print(f"An error occurred: {e}")
        return None

#for censoring
def rep(df,elements_to_replace):

    # Create a regular expression pattern to match the elements
    pattern = '|'.join(map(re.escape, elements_to_replace))

    # Replace elements with '*' in the DataFrame
    df['text'] = df['text'].str.replace(pattern, '*****', regex=True)

    return df

#to find comment IDs to report
def find_cmnt_id(df,elements_to_replace):
    # Initialize an empty list to store matching comment IDs
    matching_comment_ids = []

    for index, row in df.iterrows():
        comment_text = row['text']
        comment_id = row['Comment ID']

        for element in elements_to_replace:
            if element in comment_text:
                matching_comment_ids.append(comment_id)

    if matching_comment_ids:
        print("Matching Comment IDs:")
        for comment_id in matching_comment_ids:
            print(comment_id)
        return matching_comment_ids
    else:
        print("No matching comments found.")
        return None

@app.route('/report_all', methods=['POST'])
#report comments
def report_all():
    matching_comment_ids = session.get('matching_comment_ids')  # Retrieve the list from the session
    
    try:
        if matching_comment_ids is not None:

            for comment_id in matching_comment_ids:
                # Report each comment as spam (abuse)
                
                youtube.comments().markAsSpam(id=comment_id).execute()

                print(f"Comment with ID '{comment_id}' containing profanity has been reported as spam (abuse).")
            
            return render_template('repall1.html')
        else:
            return render_template('repall2.html')

    except Exception as e:
        print(f"An error occurred: {e}")

@app.route('/', methods=['GET', 'POST'])
#home page
def index():
    if request.method == 'POST':
        video_id = request.form['video_id']

        df = fetch_video_comments(video_id)
        matching_comment_ids = []
        elements_to_replace = ['myr', 'myre', 'മൈര്', 'Parri', 'Andi', 'Mayithandi', 'നിഗ', 'Ummb']
        matching_comment_ids = find_cmnt_id(df,elements_to_replace)
        df = rep(df,elements_to_replace)

        session['matching_comment_ids'] = matching_comment_ids  # Store the list in the session
        print('List stored in session')

        if df is not None:
            return render_template('cmnt.html', comments=df.to_html())

    return render_template('index.html', comments=None)

if __name__ == "__main__":
    app.run(debug=True)

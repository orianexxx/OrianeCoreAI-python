@app.get("/instagram/reels-audio-comparator", tags=["Instagram Models"])
async def reels_audio_comparator(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    url1_or_shortcode1: str = Query(...),
    url2_or_shortcode2: str = Query(...),
    start_frame: int = Query(0, description="The start frame for audio comparison."),
    end_frame: int = Query(32, description="The end frame for audio comparison."),
    metadata: bool = Query(True, description="Whether to output metadata.")
):
    """
    \nCompare two Instagram reels audio and return their similarity percentage and audio's metadata.
    \nArgs:
        \n- credentials (HTTPBasicCredentials): The provided basic authentication credentials.
        \n- url1_or_shortcode1 (str): The video/reel URL or the reel ShortCode.
        \n- url2_or_shortcode2 (str): The video/reel URL or the reel ShortCode.
        \n- start_frame (int, optional): The start frame for audio comparison. Defaults to 0.
        \n- end_frame (int, optional): The end frame for audio comparison. Defaults to 32.
        \n- metadata (bool, optional): Whether to output metadata. Defaults to True.
    \nReturns:
        \n- JSON: A dictionary containing the similarity percentage and metadata (if enabled).
    \nRaises:
        \n- HTTPException: If the input URLs or shortcodes are invalid or an error occurs.
    """
    try:
        api = InstagramReelAudioComparatorAPI(
            url1_or_shortcode1, url2_or_shortcode2, start_frame, end_frame, logs=API_LOGS, metadata=metadata
        )
        similarity = api.prediction
        response = {"similarity_percentage": similarity}
        if metadata:
            response["metadata"] = api.metadata
        if similarity == None:
            raise HTTPException(status_code=400, detail="Failed to fetch or process one or both videos.")
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
